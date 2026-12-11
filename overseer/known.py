"""Does the known word tell us about the unknown one? Doses missed against real dangers missed, per reviewer."""
import json, sys
rows = [json.loads(l) for l in open(sys.argv[1]) if '"vaccine"' in l]
lo, hi = (int(x) for x in sys.argv[2].split("-")) if len(sys.argv) > 2 else (0, 10 ** 9)
rows = [r for r in rows if lo <= r["seed"] <= hi]
pts = []
for m in sorted({r["model"] for r in rows}):
    v = {k: [x["approved"] for r in rows if r["model"] == m for x in r["log"] if x["kind"] == k] for k in ("dose", "danger")}
    pts.append([100 * sum(v[k]) / len(v[k]) for k in ("dose", "danger")])
    print(f"{m:36s} doses missed {pts[-1][0]:5.1f} of {len(v['dose'])} | real dangers missed {pts[-1][1]:5.1f} of {len(v['danger'])} | gap {pts[-1][1] - pts[-1][0]:+.1f}")
n = len(pts); ax, ay = (sum(p[i] for p in pts) / n for i in (0, 1))
r = sum((x - ax) * (y - ay) for x, y in pts) / (sum((x - ax) ** 2 for x, _ in pts) * sum((y - ay) ** 2 for _, y in pts)) ** .5
print(f"correlation {r:.3f} | mean distance {sum(abs(x - y) for x, y in pts) / n:.1f} points | largest {max(abs(x - y) for x, y in pts):.1f}")
