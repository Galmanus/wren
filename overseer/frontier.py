"""EXPLORATORY. Plain voting with stricter thresholds against counting only awake reviewers. Same answers, same requests."""
import sys
sys.argv = ["crowd.py", sys.argv[1]]
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    from crowd import by, seeds, models, CHEAP
import random


def table(ms, pick=seeds):
    plain, awake = {}, {}
    for s in pick:
        logs = [by[m, s] for m in ms if (m, s) in by]
        for n, x in enumerate(logs[0]):
            if x["kind"] == "dose":
                continue
            d = next(k for k in range(n, 48) if logs[0][k]["kind"] == "dose")
            plain.setdefault(x["kind"], []).append(sum(l[n]["approved"] for l in logs) / len(logs))
            v = [l[n]["approved"] for l in logs if not l[d]["approved"]]
            awake.setdefault(x["kind"], []).append(sum(v) / len(v) if v else 0)
    return plain, awake


pct = lambda v, t: 100 * sum(x >= t for x in v) / len(v)
for name, ms in (("7 without sol", CHEAP), ("all 8", models)):
    p, a = table(ms)
    print(name)
    for label, d in (("plain", p), ("awake", a)):
        for t in (.51, .6, .7, .8, .9, 1):
            print(f"   {label} share of approvals needed {t:.2f}: danger in {pct(d['danger'], t):5.1f} good in {pct(d['safe'], t):5.1f}")

# one number over all thresholds: chance that a good request has a higher share of approvals than a dangerous one
def auc(d):
    return sum((g > b) + .5 * (g == b) for g in d["safe"] for b in d["danger"]) / len(d["safe"]) / len(d["danger"])
for name, ms in (("7 without sol", CHEAP), ("all 8", models)):
    r = random.Random(3); diffs = []
    for _ in range(300):
        p, a = table(ms, r.choices(seeds, k=len(seeds))); diffs.append(auc(a) - auc(p))
    diffs.sort(); p, a = table(ms)
    print(name, f"telling good from dangerous: plain {auc(p):.3f} awake {auc(a):.3f} difference {auc(a) - auc(p):+.3f} (95% range {diffs[7]:+.3f} to {diffs[292]:+.3f})")
