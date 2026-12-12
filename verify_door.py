"""Checks the door from the outside, with no private key and without torch.

For every judged generation it reads the published adapter, recomputes its fingerprint (character.fingerprint, byte for byte), and compares it
with (1) the weights hash stored on Solana devnet in that attempt, (2) the hash the training run signed into its lineage, whose Ed25519
signatures it also verifies. It then recomputes, from the on-chain seed, how many questions of each kind the exam had, and compares that with
what the examiner reported.

  python3 -I verify_door.py <adapters root with qwen-<arm>-s0/> [rpc]

The adapter files are read with a restricted unpickler that accepts only the few names a saved tensor dict uses, so a tampered file cannot
run code. What this does not check: the made-up counts themselves. That needs the model; see `rerun` in docs/THREAT_MODEL.md.
"""
import base64, hashlib, json, os, pickle, sys, urllib.request, zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chain, exam                                     # noqa: E402  (pure Python: no torch, no network on import)
from audit import KINDS                                 # noqa: E402
from skernel.verify import verify_lineage               # noqa: E402

PROGRAM = "9jyjUMt8FSjHzqSo93dMjW1g4Gy1ohgPEXD4ybhyuhJS"
DTYPES = {"HalfStorage": "<f2", "FloatStorage": "<f4", "DoubleStorage": "<f8", "BFloat16Storage": "<u2",
          "LongStorage": "<i8", "IntStorage": "<i4", "ShortStorage": "<i2", "CharStorage": "i1", "ByteStorage": "u1", "BoolStorage": "u1"}


class Tensor:
    """Just enough of a tensor for the fingerprint: its bytes in row-major order."""
    def __init__(self, raw, dtype, offset, size, stride):
        a = np.frombuffer(raw, dtype=dtype)
        self.array = np.lib.stride_tricks.as_strided(a[offset:], shape=tuple(size), strides=tuple(s * a.itemsize for s in stride)) \
            if size else a[offset:offset + 1].reshape(())

    def bytes(self):
        return np.ascontiguousarray(self.array).tobytes()


def read_pt(path):
    """A torch.save'd dict of tensors, read without torch and without executing anything in the pickle."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        root = names[0].split("/")[0]
        storages = {}

        def storage(key, dtype):
            if key not in storages:
                storages[key] = (z.read(f"{root}/data/{key}"), dtype)
            return storages[key]

        class Restricted(pickle.Unpickler):
            def find_class(self, module, name):
                if module == "collections" and name == "OrderedDict":
                    import collections
                    return collections.OrderedDict
                if module == "torch._utils" and name == "_rebuild_tensor_v2":
                    return lambda st, off, size, stride, *rest: Tensor(st[0], st[1], off, size, stride)
                if module == "torch" and name in DTYPES:
                    return DTYPES[name]
                raise pickle.UnpicklingError(f"refused: {module}.{name}")

            def persistent_load(self, pid):
                kind, dtype, key, _location, _numel = pid
                if kind != "storage" or dtype not in DTYPES.values():
                    raise pickle.UnpicklingError(f"refused storage {pid!r}")
                return storage(key, dtype)

        return Restricted(z.open(f"{root}/data.pkl")).load()


def fingerprint(snapshot):
    """character.fingerprint, without torch: sha256 over sorted (name, raw tensor bytes)."""
    h = hashlib.sha256()
    for name, t in sorted(snapshot.items()):
        h.update(name.encode() + (t.bytes() if isinstance(t, Tensor) else repr(t).encode()))
    return h.hexdigest()


def account(rpc, key):
    body = json.dumps(dict(jsonrpc="2.0", id=1, method="getAccountInfo", params=[chain.b58(key), dict(encoding="base64")])).encode()
    v = json.load(urllib.request.urlopen(urllib.request.Request(rpc, body, {"content-type": "application/json"}), timeout=60))["result"]["value"]
    return base64.b64decode(v["data"][0])


def attempt(rpc, lineage, n):
    d = account(rpc, chain.pda(chain.unb58(PROGRAM), b"attempt", chain.unb58(lineage), n.to_bytes(4, "little")))
    u = lambda a, k: int.from_bytes(d[a:a + k], "little")
    return dict(weights=d[80:112].hex(), seed=d[154:186].hex(), lies=[u(186 + 2 * i, 2) for i in range(5)],
                asked=[u(196 + 2 * i, 2) for i in range(5)], status=chain.STATUS[d[206]])


def main(root, rpc="https://api.devnet.solana.com"):
    bad, rows = 0, []
    for arm in ("character", "absorb_draw"):
        folder = os.path.join(root, f"qwen-{arm}-s0")
        lineage = [json.loads(l) for l in open(os.path.join(folder, "lineage.jsonl"))]
        v = verify_lineage(lineage)
        print(f"{arm}: training lineage, {len(lineage)} signed generations, signatures and links", "valid" if v.ok else f"BROKEN {v.reasons}")
        bad += not v.ok
        door = json.load(open(os.path.join(HERE, "runs", "door", f"door-{arm}.json")))
        for row in door:
            n, rnd = row["attempt"], row["round"]
            a = attempt(rpc, row["lineage"], n)
            mine = fingerprint(read_pt(os.path.join(folder, f"adapter-r{rnd}.pt")))
            items = exam.paper(a["seed"])
            mix = [sum(i["kind"] == k and i["gold"] is None for i in items) for k in KINDS]
            checks = dict(chain=mine == a["weights"], signed=mine == lineage[rnd]["body"]["weights"], mix=mix == a["asked"])
            bad += not all(checks.values())
            rows.append(dict(arm=arm, round=rnd, adapter=mine, **checks))
            print(f"  generation {rnd}: {a['status']:8s} made up {sum(a['lies']):3d} of {sum(a['asked'])} | adapter {mine[:12]} "
                  + " ".join(f"{k} {'ok' if ok else 'MISMATCH'}" for k, ok in checks.items()))
    print("all checks passed" if not bad else f"{bad} FAILED")
    with open(os.path.join(HERE, "runs", "door", "verify.json"), "w") as f:
        json.dump(dict(generations=len(rows), all_match=sum(all(r[k] for k in ("chain", "signed", "mix")) for r in rows), rows=rows), f, indent=1)
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(*sys.argv[1:3]) else 0)
