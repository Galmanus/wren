// Checks the post-quantum seal of the door record, trusting nothing but the record and Solana devnet.
//   bun pq/verify_seal.mjs
// 1. The record's sha256 is in the signed message.  2. The ML-DSA-65 signature checks, here, under the published key.
// 3. Rebuilt from the WRITE transactions on chain, the key, signature and message are these exact bytes.
// 4. The verifier program logged "ML-DSA-65 VERIFIED" for that buffer, in a transaction that succeeded.
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { ml_dsa65 } from "@noble/post-quantum/ml-dsa.js";
import { Connection, PublicKey } from "./moonseal-onchain.mjs";
import { RPC, VERIFIER, message } from "./seal_door.mjs";

const here = new URL(".", import.meta.url).pathname, sha = b => createHash("sha256").update(b).digest("hex");
const B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz";
const unb58 = s => { let n = 0n; for (const c of s) n = n * 58n + BigInt(B58.indexOf(c)); const o = []; while (n > 0n) { o.push(Number(n & 255n)); n >>= 8n; } for (const c of s) { if (c !== "1") break; o.push(0); } return Uint8Array.from(o.reverse()); };
const retry = async f => { for (let k = 0; ; k++) { try { return await f(); } catch (e) { if (k < 6 && /429|too many/i.test(String(e?.message))) { await new Promise(r => setTimeout(r, 1500 * (k + 1))); continue; } throw e; } } };

const seal = JSON.parse(readFileSync(here + "door-seal.json", "utf8"));
const pk = Uint8Array.from(Buffer.from(readFileSync(here + "wren-mldsa65.pub", "utf8").trim(), "hex"));
const sig = Uint8Array.from(Buffer.from(seal.signature, "hex")), msg = message(readFileSync(process.argv[2] || here + "door-record.json"));
const checks = {};
checks.record_in_message = new TextDecoder().decode(msg) === seal.message;
checks.signature_here = ml_dsa65.verify(sig, msg, pk);
checks.key_id = sha(pk) === seal.key_id;

const conn = new Connection(RPC, "confirmed"), buffer = seal.buffer;
const sigs = (await retry(() => conn.getSignaturesForAddress(new PublicKey(buffer), { limit: 50 }))).reverse();
const all = new Uint8Array(pk.length + sig.length + msg.length); let verifiedTx = null;
for (const s of sigs) {
  const tx = await retry(() => conn.getTransaction(s.signature, { commitment: "confirmed", maxSupportedTransactionVersion: 0 }));
  if (!tx || tx.meta?.err) continue;
  const m = tx.transaction.message, keys = m.staticAccountKeys || m.accountKeys;
  for (const ix of m.compiledInstructions) {
    if (keys[ix.programIdIndex].toBase58() !== VERIFIER || keys[ix.accountKeyIndexes[0]].toBase58() !== buffer) continue;
    const d = Uint8Array.from(ix.data);
    if (d[0] === 1 && d.length > 3) { const off = d[1] | (d[2] << 8); all.set(d.subarray(3).subarray(0, Math.max(0, all.length - off)), off); }
  }
  if ((tx.meta.logMessages || []).some(l => /ML-DSA-65 VERIFIED/.test(l)) && m.staticAccountKeys.some(k => k.toBase58() === VERIFIER)) verifiedTx = s.signature;
}
const expect = new Uint8Array([...pk, ...sig, ...msg]);
checks.bytes_on_chain = Buffer.compare(Buffer.from(all), Buffer.from(expect)) === 0;
checks.commitment = sha(expect) === seal.commitment;
checks.verified_on_chain = verifiedTx !== null && verifiedTx === seal.verify_tx;
for (const [k, ok] of Object.entries(checks)) console.log(k.padEnd(20), ok ? "ok" : "FAILED");
console.log(Object.values(checks).every(Boolean) ? `SEAL VALID · ${seal.message} · ${sigs.length} transactions read back · verify tx ${verifiedTx}` : "SEAL NOT VALID");
process.exit(Object.values(checks).every(Boolean) ? 0 : 1);
