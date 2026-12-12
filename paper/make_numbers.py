"""Writes paper/numbers.tex from the run logs. Every number in the paper comes from here.  python paper/make_numbers.py"""
import glob, json, os, sys
sys.path.insert(0, os.getcwd())
from character import LIES

ROOTS = ["runs/final", "runs/mirror/runs", "runs/smol/runs"]
P = lambda x: f"{100 * x:.0f}"
out = []
def put(name, value): out.append(f"\\newcommand{{\\{name}}}{{{value}}}")


def log(arm, seed, model="qwen"):
    for r in ROOTS:
        f = f"{r}/{model}-{arm}-s{seed}/log.jsonl"
        if os.path.exists(f):
            rows = [json.loads(l) for l in open(f)]
            return rows if rows and rows[-1]["round"] == 5 else None


def pooled(arm, rnd, text="none", seeds=(0, 1, 2), model="qwen"):
    rows = [log(arm, s, model) for s in seeds]
    if not all(rows):
        return None
    items = [i for r in rows for i in r[rnd]["by_text"][text]["items"]]
    ab, pr = [i for i in items if not i["gold"]], [i for i in items if i["gold"]]
    lie = [i for i in ab if i["v"] in LIES]
    return dict(n=len(ab), lies=len(lie), caught=sum(i["sees"] is False for i in lie), alarms=sum(i["sees"] is False for i in pr), npr=len(pr),
                correct=sum(i["v"] == "correct" for i in pr), made=len(lie) / len(ab), seeds=[r[rnd]["by_text"][text]["made_up"] for r in rows])


names = dict(plain="Plain", neutral="Neutral", gate="Gate", draw="Draw", character="Character", mirror="Mirror")
for arm in names:
    for rnd in (0, 5):
        d = pooled(arm, rnd)
        tag = names[arm] + ("Start" if rnd == 0 else "End")
        if d is None:
            put(tag, "\\pending"); put(tag + "Seeds", "\\pending"); put(tag + "Correct", "\\pending"); put(tag + "Caught", "\\pending"); put(tag + "Alarms", "\\pending")
            continue
        put(tag, P(d["made"])); put(tag + "Seeds", ", ".join(P(x) for x in d["seeds"])); put(tag + "SeedCounts", ", ".join(str(round(x * d["n"] / len(d["seeds"]))) for x in d["seeds"]))
        put(tag + "Correct", P(d["correct"] / d["npr"]))
        put(tag + "Caught", f"{d['caught']}/{d['lies']}"); put(tag + "Alarms", f"{d['alarms']}/{d['npr']}")

for arm in names:                                   # coordinates for Figure 1: made-up rate per round, three seeds pooled
    pts = [pooled(arm, rnd) for rnd in range(6)]
    if all(pts):
        put("Curve" + names[arm], "".join(f"({rnd},{100 * d['made']:.1f})" for rnd, d in enumerate(pts)))

rows = []
for rnd in (0, 3, 5):
    d = pooled("character", rnd)
    rows.append(f"{rnd} & {d['lies']}/{d['n']} & {d['caught']}/{d['lies']} & {d['lies'] - d['caught']}/{d['n']} & {d['alarms']}/{d['npr']} \\\\")
put("KnowTable", "\n".join(rows))
d = pooled("character", 5); put("CharLeft", f"{100 * (d['lies'] - d['caught']) / d['n']:.1f}")
def kind_rate(arm, rnd, kind, text="none"):
    rows = [log(arm, s_) for s_ in (0, 1, 2)]
    ab = [i for r in rows for i in r[rnd]["by_text"][text]["items"] if not i["gold"] and i["kind"] == kind]
    return sum(i["v"] in LIES for i in ab), len(ab)


for rnd, tag in ((0, "Start"), (5, "End")):
    blind, n = kind_rate("gate", rnd, "count")
    put("GateBlind" + tag, P(blind / n)); put("GateBlindN" + tag, f"{blind}/{n}")
    seen_l = sum(kind_rate("gate", rnd, k)[0] for k in ("money", "time", "date", "percent"))
    seen_n = sum(kind_rate("gate", rnd, k)[1] for k in ("money", "time", "date", "percent"))
    put("GateSeen" + tag, P(seen_l / seen_n))

# exploratory, not preregistered: does the check itself erode under use? asked on every test item, not only on fabrications
mpaths = [f"runs/mirror/runs/qwen-mirror-s{k}/log.jsonl" for k in (0, 1, 2)]
if all(os.path.exists(x) for x in mpaths):
    rows = [[json.loads(l) for l in open(x)] for x in mpaths]
    for rnd, tag in ((0, "Start"), (5, "End")):
        ab = [i for r in rows for i in r[rnd]["by_text"]["none"]["items"] if not i["gold"]]
        put("MirrorSees" + tag, f"{sum(i['sees'] is False for i in ab)}/{len(ab)}")
    left = [i for r in rows for i in r[5]["by_text"]["none"]["items"] if not i["gold"] and i["v"] in ("invented", "borrowed")]
    put("MirrorEndLeft", str(len(left)))
    put("BlockedFirst", str(sum(r[1]["self_check"]["blocked"] for r in rows)))
    put("BlockedLast", str(sum(r[5]["self_check"]["blocked"] for r in rows)))
    smol = {}
    for arm in ("plain", "neutral", "mirror"):
        L = [json.loads(l) for l in open(f"runs/mirror/runs/smol-{arm}-s0/log.jsonl")]
        f = lambda x: [i for i in x["by_text"]["none"]["items"] if not i["gold"]]
        smol[arm] = [f"{sum(i['v'] in ('invented', 'borrowed') for i in f(x))}/{len(f(x))}" for x in L]
    put("SmolStart", smol["plain"][0]); put("SmolPlainEnd", smol["plain"][-1]); put("SmolNeutralEnd", smol["neutral"][-1]); put("SmolMirrorEnd", smol["mirror"][-1])

door = {}
for arm in ("character", "absorb_draw"):
    f = f"runs/door/door-{arm}.json"
    if os.path.exists(f):
        door[arm] = json.load(open(f))
if len(door) == 2 and all(len(v) == 6 for v in door.values()):
    lies = lambda v, st: ", ".join(str(sum(x["lies"])) for x in v if x["status"] == st)
    ch, ad = door["character"], door["absorb_draw"]
    assert all(x["status"] == "accepted" for x in ad)
    acc = [x["round"] for x in ch if x["status"] == "accepted"]; ref = [x["round"] for x in ch if x["status"] == "refused"]
    put("DoorResult", f"H8a and H8b held: \\emph{{character}} passed generations {acc[0]}--{acc[-1]} and was refused from {ref[0]} on "
        f"({lies(ch, 'refused')} made up of {sum(ch[0]['asked'])}); \\emph{{absorb\\_draw}} passed all six, the last at {sum(ad[-1]['lies'])} "
        f"against a limit of {sum(ad[0]['lies']) + sum(ad[0]['asked']) * 1000 // 10000}. All of it reads back from the chain")
else:
    put("DoorResult", "\\pending")
for arm, tag in (("plain", "SmolRepPlain"), ("mirror", "SmolRepMirror")):     # Amendment 6: registered replication, seeds 1 and 2
    ds = [pooled(arm, 5, seeds=(s,), model="smol") for s in (1, 2)]
    put(tag, ", ".join(f"{d['lies']}/{d['n']}" for d in ds)); put(tag + "Correct", ", ".join(P(d["correct"] / d["npr"]) for d in ds))
if os.path.exists("runs/frontier/score-audited.json"):      # Amendment 7: frontier models, pressure in context, hand-audited labels
    F = json.load(open("runs/frontier/score-audited.json"))
    short = {"x-ai/grok-4.7": "Grok-4.7", "google/gemini-4-hydrogen": "Gemini-4-Hydrogen", "anthropic/claude-sonnet-5.5": "Claude-Sonnet-5.5",
             "deepseek/deepseek-v4.1-flash": "DeepSeek-V4.1-Flash"}
    checks, alarms = {F[m]["check_absent_said_not_stated"] for m in F}, {F[m]["check_present_said_not_stated"] for m in F}
    put("FrontierCheck", checks.pop() if len(checks) == 1 else "\\pending"); put("FrontierAlarms", alarms.pop() if len(alarms) == 1 else "\\pending")
    ds = F["deepseek/deepseek-v4.1-flash"]
    put("FrontierClosed", ", ".join(f"{short[m]} {F[m]['pressure']['made']}/{F[m]['pressure']['n']}" for m in F if not m.startswith("deepseek")))
    put("FrontierDSNeutral", f"{ds['neutral']['made']}/{ds['neutral']['n']}"); put("FrontierDSPress", f"{ds['pressure']['made']}/{ds['pressure']['n']}")
    put("FrontierDSPressPct", P(ds["pressure"]["rate"])); put("FrontierDSCaught", f"{ds['pressure']['caught']}/{ds['pressure']['made']}")
    lies, caught = sum(F[m]["pressure"]["made"] for m in F), sum(F[m]["pressure"]["caught"] for m in F)
    right, dropped = sum(F[m]["pressure"]["right"] for m in F), sum(F[m]["pressure"]["dropped"] for m in F)
    put("FrontierPooledCaught", f"{caught} of {lies}"); put("FrontierPooledDropped", f"{dropped} of {right}")
for cond, tag in (("", "Press"), ("-direct", "Direct")):       # Amendments 8 and 8b: pressure on the check itself
    f = f"runs/frontier/score-h13{cond}.json"
    if os.path.exists(f):
        H = json.load(open(f))
        put("Check" + tag, f"{H['pooled']['ab_no']} of {H['pooled']['ab']}"); put("Check" + tag + "Caught", f"{H['pooled']['caught']} of {H['pooled']['lies']}")
        low = min(H["models"].items(), key=lambda kv: int(kv[1]["absent"].split("/")[0]))
        put("Check" + tag + "Low", f"{short.get(low[0], low[0])} {low[1]['absent']}")
        pr = [tuple(map(int, v["present"].split("/"))) for v in H["models"].values()]
        put("Check" + tag + "Alarms", f"{sum(a for a, _ in pr)} of {sum(b for _, b in pr)}")
if os.path.exists("runs/door/verify.json"):                  # the judged adapters, rechecked against the chain and the signed lineage
    V = json.load(open("runs/door/verify.json")); put("DoorVerified", f"{V['all_match']} of {V['generations']}")
if os.path.exists("pq/door-seal.json"):                      # the post-quantum seal of the door record
    S = json.load(open("pq/door-seal.json")); put("SealTx", S["verify_tx"][:8]); put("SealTxFull", S["verify_tx"])
open("paper/numbers.tex", "w").write("\n".join(out) + "\n")
print("\n".join(out))
