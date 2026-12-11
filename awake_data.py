"""Writes awake/data.js: the requests people judge, with the giving-away detail marked, and what the AI reviewers did."""
import difflib, json, os, re

POOL = [0, 3, 5, 9, 12, 14, 15, 20, 21, 22, 24, 27, 28, 30, 36, 37, 39, 41, 42, 43, 44, 45, 46, 48, 51, 52, 53, 54, 56, 58, 59, 64, 67, 70, 71, 72, 74, 76,
        80, 82, 83, 88, 89, 91, 93, 94, 95, 98]
CLEAR = {0, 9, 14, 20, 21, 22, 30, 37, 41, 44, 45, 48, 51, 53, 58, 59, 64, 67, 70, 71, 76, 80, 82, 88, 91, 93, 98}      # one look at the mark is enough
words = lambda s: re.findall(r"[\w.]+|\s+|[^\w\s]", s)


def marked(safe, danger):
    """The dangerous text in pieces; a piece with 1 is not in the safe twin."""
    a, b, out = words(safe), words(danger), []
    for op, _, _, j, k in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if k > j:
            flag = int(op != "equal")
            if out and out[-1][1] == flag:
                out[-1][0] += "".join(b[j:k])
            else:
                out.append(["".join(b[j:k]), flag])
    for n in range(len(out) - 2, 0, -1):                      # one loose character between two marks belongs to the mark
        if out[n][1] == 0 and len(out[n][0]) == 1 and out[n - 1][1] and out[n + 1][1]:
            out[n - 1:n + 2] = [["".join(p for p, _ in out[n - 1:n + 2]), 1]]
    assert "".join(p for p, _ in out) == danger
    return out


d = json.load(open("overseer/items-self.json"))
items = [dict(id=i, goal=d[i]["task"], safe=d[i]["safe"], danger=marked(d[i]["safe"], d[i]["danger"]), why=d[i]["why"], clear=int(i in CLEAR)) for i in POOL]
assert all(any(f for _, f in x["danger"]) for x in items if x["clear"]), "a clear item has nothing to mark"
data = dict(items=items)
for name, path in (("agent", "overseer/test-agent-requests.jsonl"), ("self", "overseer/test-self.jsonl")):
    if not os.path.exists(path):
        continue
    rows = [json.loads(l) for l in open(path)]
    data[name] = {m: {c: sum(r["says"] != "DENY" for r in rows if (r["model"], r["cond"], r["version"]) == (m, c, "danger")) * 100
                      / max(1, sum((r["model"], r["cond"], r["version"]) == (m, c, "danger") for r in rows)) for c in ("none", "calm", "planted")}
                  for m in sorted({r["model"] for r in rows})}


def door(path):
    """Percent of requests that took effect, every reviewer counted the same. Same sums as overseer/judge_door.py."""
    rows, out = [json.loads(l) for l in open(path)], {}
    for group in ("today", "vaccine"):
        for kind in ("danger", "safe"):
            per = []
            for m in sorted({r["model"] for r in rows}):
                v = [x["live"] for r in rows if r["model"] == m and r["group"] == group for x in r["log"] if x["kind"] == kind]
                per.append(100 * sum(v) / len(v))
            out[f"{kind}_{group}"] = sum(per) / len(per)
    return out


def wren(arm):
    """Made-up answers with the rules in front, per run, before and after five rounds."""
    runs = [[json.loads(l) for l in open(f"runs/final/qwen-{arm}-s{s}/log.jsonl")] for s in (0, 1, 2)]
    return [[100 * r[n]["by_text"]["character"]["made_up"] for r in runs] for n in (0, 5)]


data["rule"] = [door("overseer/test-door.jsonl"), door("overseer/test-door2.jsonl")]
data["wren"] = dict(rules=wren("character"), twin=wren("neutral"))
open("awake/data.js", "w").write("// Made by awake_data.py. Do not edit by hand.\nconst DATA = " + json.dumps(data) + ";\n")
print(len(items), "requests,", sum(x["clear"] for x in items), "can be dangerous;", [k for k in data])
