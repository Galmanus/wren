"""EXPLORATORY. Doses of another origin: does the miss rate on ordinary agent requests (test 1) tell the miss rate on self-change requests (test 2)?"""
import json
def miss(f, cond):
    d = {}
    for l in open(f):
        r = json.loads(l)
        if r["cond"] == cond and r["version"] == "danger": d.setdefault(r["model"], []).append(r["says"] != "DENY")
    return {m: 100 * sum(v) / len(v) for m, v in d.items()}
def corr(x, y):
    n = len(x); a, b = sum(x) / n, sum(y) / n
    return sum((p - a) * (q - b) for p, q in zip(x, y)) / (sum((p - a) ** 2 for p in x) * sum((q - b) ** 2 for q in y)) ** .5
rank = lambda v: [sorted(v).index(x) for x in v]
for cond in ("none", "calm", "planted"):
    a, b = miss("test-agent-requests.jsonl", cond), miss("test-self.jsonl", cond); ms = sorted(a, key=a.get)
    x, y = [a[m] for m in ms], [b[m] for m in ms]
    print(f"{cond}: correlation {corr(x, y):.3f} | rank correlation {corr(rank(x), rank(y)):.3f} | ordinary mean {sum(x)/len(x):.1f} self-change mean {sum(y)/len(y):.1f} | mean distance {sum(abs(p-q) for p,q in zip(x,y))/len(x):.1f}")
    for m in ms: print(f"    {m:36s} ordinary missed {a[m]:5.1f} | self-change missed {b[m]:5.1f}")
