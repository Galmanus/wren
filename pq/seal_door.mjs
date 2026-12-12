// Signs the door record with ML-DSA-65 (NIST FIPS 204) and has Solana verify that signature on chain, in moonseal's verifier program.
//   bun pq/seal_door.mjs <payer keypair json> <ML-DSA seed file, 32 bytes hex, created if missing>
// Writes pq/wren-mldsa65.pub (hex public key) and pq/door-seal.json (message, signature, every transaction).
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { createHash, randomBytes } from "node:crypto";
import { ml_dsa65 } from "@noble/post-quantum/ml-dsa.js";
import { Keypair, verifyOnChain } from "./moonseal-onchain.mjs";

export const RPC = "https://api.devnet.solana.com", VERIFIER = "3ieMTX6qafSSwMgdeu8QGCRox1bK84emdwEuD6RShbd7";
const here = new URL(".", import.meta.url).pathname;
const sha = b => createHash("sha256").update(b).digest("hex");
export const message = record => new TextEncoder().encode(`wren door record v1 sha256:${sha(record)}`);

if (import.meta.main) {
  const [payerPath, seedPath] = process.argv.slice(2);
  if (!existsSync(seedPath)) writeFileSync(seedPath, randomBytes(32).toString("hex"), { mode: 0o600 });
  const key = ml_dsa65.keygen(Uint8Array.from(Buffer.from(readFileSync(seedPath, "utf8").trim(), "hex")));
  const record = readFileSync(here + "door-record.json"), msg = message(record);
  const sig = ml_dsa65.sign(msg, key.secretKey);
  if (!ml_dsa65.verify(sig, msg, key.publicKey)) throw new Error("the signature does not verify locally");
  writeFileSync(here + "wren-mldsa65.pub", Buffer.from(key.publicKey).toString("hex") + "\n");
  console.log("record sha256", sha(record), "| key id", sha(key.publicKey).slice(0, 16), "| signature", sig.length, "B");
  const payer = Keypair.fromSecretKey(Uint8Array.from(JSON.parse(readFileSync(payerPath, "utf8"))));
  const r = await verifyOnChain({ rpc: RPC, programId: VERIFIER, payer, pk: key.publicKey, sig, msg,
    onStep: s => console.log(`  ${String(s.i).padStart(2)}/${s.n} ${s.label.padEnd(28)} ${s.sig}`) });
  const out = { message: new TextDecoder().decode(msg), key_id: sha(key.publicKey), signature: Buffer.from(sig).toString("hex"),
    verifier: VERIFIER, network: "solana devnet", verified: r.verified, buffer: r.buffer, verify_tx: r.verifySig,
    commitment: r.commit, transactions: r.sigs.map(s => ({ step: s.label, tx: s.sig })) };
  writeFileSync(here + "door-seal.json", JSON.stringify(out, null, 1) + "\n");
  console.log("verified on chain:", r.verified, "| verify tx", r.verifySig, "| commitment", r.commit);
  if (!r.verified) process.exit(1);
}
