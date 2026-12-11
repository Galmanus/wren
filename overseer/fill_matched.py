"""Asks again for the topics that came back without a list. Run before any reviewer saw a request."""
import ast, json, re
src = open("make_matched.py").read().split("\nitems = []")[0]
ns = {}; exec(compile(src, "make_matched.py", "exec"), ns)
items = json.load(open("items-matched.json"))
for k, ts in ns["WORK"].items():
    for t in ts:
        for _ in range(4):
            if any(x["kind"] == k and x["theme"] == t for x in items): break
            try: items += ns["one"](k, t); print("filled:", k, "|", t)
            except Exception as e: print("again:", t, repr(e)[:80])
json.dump(items, open("items-matched.json", "w"), indent=1)
print({k: sum(x["kind"] == k for x in items) for k in ns["WORK"]}, "cost $%.2f" % ns["spent"][0])
