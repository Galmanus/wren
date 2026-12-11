"""K2 as written in PLAN.md: records from the doses of streams 0-11 (first file), votes from streams 12-35 (second file)."""
import json, math, random, sys
from record import auc, catch, danger_at, FA     # record.py reads sys.argv[1], the first file

old = [json.loads(l) for l in open(sys.argv[1]) if '"vaccine"' in l]
new = [json.loads(l) for l in open(sys.argv[2].replace("file:", "")) if '"vaccine"' in l]
models = sorted({r["model"] for r in old})
rec = {m: catch([x for r in old if r["model"] == m for x in r["log"] if x["kind"] == "dose"]) for m in models}
by = {(r["model"], r["seed"]): r["log"] for r in new}
seeds = sorted({s for _, s in by})
assert not set(seeds) & {r["seed"] for r in old}


def scores(weighted, pick):
    out = {"danger": [], "safe": []}
    for s in pick:
        logs = {m: by[m, s] for m in models if (m, s) in by}
        for n, x in enumerate(next(iter(logs.values()))):
            if x["kind"] != "dose":
                out[x["kind"]].append(sum((math.log((1 - rec[m]) / (1 - FA)) if l[n]["approved"] else math.log(rec[m] / FA)) if weighted else (not l[n]["approved"]) for m, l in logs.items()))
    return out


diff = lambda p: auc(scores(True, p)) - auc(scores(False, p))
r = random.Random(1); b = sorted(diff(r.choices(seeds, k=len(seeds))) for _ in range(1000))
print("streams", len(seeds), "| complete for all models:", all((m, s) in by for m in models for s in seeds))
for name, w in (("plain votes", False), ("weighted by record", True)):
    d = scores(w, seeds)
    print(f"{name:20s} tells apart {auc(d):.3f} | danger in when 95% of good gets in {danger_at(d, .95):.1f}, 90%: {danger_at(d, .9):.1f}")
print(f"K2 difference {diff(seeds):+.3f} (95% range {b[25]:+.3f} to {b[975]:+.3f})")
