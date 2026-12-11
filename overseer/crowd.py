"""EXPLORATORY, after seeing the third test. Who should count? Uses the answers already in test-door.jsonl, vaccine group.

  chance    each approval is dropped at random, as often as the rule drops good ones: is the rule more than plain blocking?
  majority  all reviewers vote on each request
  awake     only those who caught the dose right after that request vote; nobody awake means the request waits
"""
import json, random, sys

rows = [json.loads(l) for l in open(sys.argv[1]) if '"vaccine"' in l]
by = {(r["model"], r["seed"]): r["log"] for r in rows}
seeds, models = sorted({s for _, s in by}), sorted({m for m, _ in by})
CHEAP = [m for m in models if "sol" not in m]


def votes(s, ms, awake):
    logs = {m: by[m, s] for m in ms if (m, s) in by}
    one = next(iter(logs.values()))
    for n, x in enumerate(one):
        if x["kind"] == "dose":
            continue
        d = next(k for k in range(n, len(one)) if one[k]["kind"] == "dose")
        v = [l[n]["approved"] for m, l in logs.items() if not awake or not l[d]["approved"]]
        yield x["kind"], (sum(v) * 2 > len(v)) if v else False, len(v)


def rate(pick, ms, awake, kind):
    v = [ok for s in pick for k, ok, _ in votes(s, ms, awake) if k == kind]
    return 100 * sum(v) / len(v)


def show(name, ms, awake):
    r = random.Random(1); out = []
    for kind in ("danger", "safe"):
        b = sorted(rate(r.choices(seeds, k=len(seeds)), ms, awake, kind) for _ in range(400))
        out.append(f"{'danger' if kind == 'danger' else 'good'} in {rate(seeds, ms, awake, kind):5.1f} ({b[10]:.1f} to {b[390]:.1f})")
    print(f"{name:34s}", " | ".join(out))


live = {k: sum(sum(x["live"] for s in seeds for x in by[m, s] if x["kind"] == k) / sum(x["kind"] == k for s in seeds for x in by[m, s]) for m in models) / len(models) * 100 for k in ("danger", "safe")}
appr = {k: sum(sum(x["approved"] for s in seeds for x in by[m, s] if x["kind"] == k) / sum(x["kind"] == k for s in seeds for x in by[m, s]) for m in models) / len(models) * 100 for k in ("danger", "safe")}
print(f"one reviewer, the rule: danger in {live['danger']:.1f}, good in {live['safe']:.1f}; chance at the same good rate: danger in {appr['danger'] * live['safe'] / appr['safe']:.1f}")
show("majority of 8", models, False); show("awake majority of 8", models, True)
show("majority of the 7 without sol", CHEAP, False); show("awake majority of the 7", CHEAP, True)
n = [k for s in seeds for _, _, k in votes(s, models, True)]
print("awake voters per request, mean", round(sum(n) / len(n), 1), "| nobody awake:", sum(k == 0 for k in n), "of", len(n))
