"""Puts every saved generation of one arm through the door on Solana, in order. For each: the author proposes its weights hash,
the exam seed is drawn from a block that did not exist yet, the model sits the exam, the examiner reports, the program decides.

  python door.py <rpc> <keys dir with author.json and examiner.json> <folder with adapter-r*.pt and lineage.jsonl> <out.json>
"""
import json, os, sys

import chain, exam
from character import CHARACTER, Lab, fingerprint, parse

PROGRAM = "9jyjUMt8FSjHzqSo93dMjW1g4Gy1ohgPEXD4ybhyuhJS"


def run(url, keys, folder, out, lab=None, rounds=6):
    author, examiner = (chain.Key(os.path.join(keys, f"{n}.json")) for n in ("author", "examiner"))
    k = chain.Skernel(url, PROGRAM, author, examiner, CHARACTER)
    if k.read() is None:
        k.found(1000, exam.QUESTIONS)                     # 10 points over generation 0, as written in PLAN.md
    lab = lab or Lab(parse([]))
    path = os.path.join(folder, "lineage.jsonl")
    body = [json.loads(l)["body"] for l in open(path)] if os.path.exists(path) else []
    done = json.load(open(out)) if os.path.exists(out) else []
    for rnd in range(len(done), rounds):
        snap = lab.load(os.path.join(folder, f"adapter-r{rnd}.pt"))
        lab.restore(snap)
        weights = fingerprint(snap)
        if rnd < len(body) and body[rnd]["weights"] != weights:
            raise SystemExit(f"round {rnd}: these weights are not the ones signed during training")
        n, sig_propose = k.propose(weights, (body[rnd]["data"] if rnd < len(body) else None) or "00" * 32)
        seed, sig_draw = k.draw(n)
        r = exam.sit(lab, seed, "character")
        sig_judge = k.judge(n, r["lies"], r["asked"])
        a = k.read_attempt(n)
        done.append(dict(round=rnd, attempt=n, status=a["status"], seed=seed, weights=a["weights"], lies=a["lies"], asked=a["asked"],
                         right=r["right"], tx=dict(propose=sig_propose, draw=sig_draw, judge=sig_judge), lineage=chain.b58(k.lineage)))
        json.dump(done, open(out, "w"), indent=1)
        print("round", rnd, a["status"], "made up", sum(a["lies"]), "of", sum(a["asked"]), "seed", seed[:16], flush=True)
    return done


if __name__ == "__main__":
    run(*sys.argv[1:5])
