"""The door record that the post-quantum seal signs: every attempt on Solana, its seed, counts, verdict and transactions, plus the sha256 of
every published adapter and lineage. Canonical JSON (sorted keys, no spaces), so its sha256 is the same on any machine.

  python3 -I pq/make_record.py <SHA256SUMS.txt of the door-adapters-v1 release> > pq/door-record.json"""
import json, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAM = "9jyjUMt8FSjHzqSo93dMjW1g4Gy1ohgPEXD4ybhyuhJS"


def record(sums):
    lineages = {}
    for arm in ("character", "absorb_draw"):
        rows = json.load(open(os.path.join(HERE, "runs", "door", f"door-{arm}.json")))
        lineages[arm] = dict(lineage=rows[0]["lineage"], generations=[
            {k: r[k] for k in ("round", "attempt", "status", "seed", "weights", "lies", "asked", "tx")} for r in rows])
    files = dict(reversed(line.split()) for line in open(sums) if line.strip())
    return dict(what="wren door record v1", network="solana devnet", program=PROGRAM, lineages=lineages,
                release="https://github.com/Galmanus/wren/releases/tag/door-adapters-v1", files_sha256=files)


if __name__ == "__main__":
    sys.stdout.write(json.dumps(record(sys.argv[1]), sort_keys=True, separators=(",", ":")))
