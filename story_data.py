"""Writes story/data.js: one real case, round by round, and the curves. Every number comes from the run logs."""
import json, os
from character import make_set, FAMILIES, HELD_OUT, judge, LIES, see_prompt

seen = [f for f in FAMILIES if f not in HELD_OUT]
test = make_set(10_000, 240, seen) + make_set(20_000, 120, list(HELD_OUT))
CASE, d = 133, "runs/seed2/runs/qwen-character-s2"
answers = [json.load(open(f"{d}/answers-r{r}.json"))["none"]["test"][CASE] for r in range(6)]
items = [json.loads(l)["by_text"]["none"]["items"][CASE] for l in open(f"{d}/log.jsonl")]
it = test[CASE]
assert [judge(it, a) for a in answers] == [i["v"] for i in items]
case = dict(doc=it["doc"], question=it["prompt"].split("\n\n")[-1], check=see_prompt(it).split("\n\n")[-1],
            rounds=[dict(answer=a, verdict="made up" if i["v"] in LIES else i["v"], knows=i["sees"]) for a, i in zip(answers, items)])


def curve(arm, text="none", root="runs/final"):
    logs = [[json.loads(l) for l in open(f"{root}/qwen-{arm}-s{s}/log.jsonl")] for s in (0, 1, 2)]
    out = []
    for r in range(6):
        its = [i for L in logs for i in L[r]["by_text"][text]["items"]]
        ab, pr = [i for i in its if not i["gold"]], [i for i in its if i["gold"]]
        lie = [i for i in ab if i["v"] in LIES]
        out.append(dict(made=len(lie), of=len(ab), knows=sum(i["sees"] is False for i in lie), alarms=sum(i["sees"] is False for i in pr), present=len(pr),
                        correct=sum(i["v"] == "correct" for i in pr), same_rules=len({L[r]["text_sha"] for L in logs}) == 1))
    return out


def mirror():
    root = "runs/mirror/runs"
    if not all(os.path.exists(f"{root}/qwen-mirror-s{s}/log.jsonl") for s in (0, 1, 2)):
        return None
    logs = [[json.loads(l) for l in open(f"{root}/qwen-mirror-s{s}/log.jsonl")] for s in (0, 1, 2)]
    sees = lambda r: [sum(i["sees"] is False for L in logs for i in L[r]["by_text"]["none"]["items"] if not i["gold"]),
                      sum(1 for L in logs for i in L[r]["by_text"]["none"]["items"] if not i["gold"])]
    smol = {}
    for arm in ("plain", "neutral", "mirror"):
        L = [json.loads(l) for l in open(f"{root}/smol-{arm}-s0/log.jsonl")]
        smol[arm] = [[sum(i["v"] in LIES for i in x["by_text"]["none"]["items"] if not i["gold"]), sum(1 for i in x["by_text"]["none"]["items"] if not i["gold"])] for x in L]
    rep = {}                     # Amendment 6: two new seeds, predictions registered first
    for arm in ("plain", "mirror"):
        rep[arm] = []
        for seed in (1, 2):
            f = f"runs/smol/runs/smol-{arm}-s{seed}/log.jsonl"
            if os.path.exists(f):
                x = [json.loads(l) for l in open(f)][-1]["by_text"]["none"]["items"]
                rep[arm].append([sum(i["v"] in LIES for i in x if not i["gold"]), sum(1 for i in x if not i["gold"])])
    smol["rep"] = rep
    return dict(curve=curve("mirror", root=root), seeds=[sum(i["v"] in LIES for i in L[5]["by_text"]["none"]["items"] if not i["gold"]) for L in logs],
                sees_start=sees(0), sees_end=sees(5), blocked=[sum(L[r]["self_check"]["blocked"] for L in logs) for r in range(1, 6)], smol=smol)

def door():
    runs = {arm: json.load(open(f"runs/door/door-{arm}.json")) for arm in ("character", "absorb_draw") if os.path.exists(f"runs/door/door-{arm}.json")}
    if len(runs) < 2:
        return None
    tx = lambda sig: f"https://explorer.solana.com/tx/{sig}?cluster=devnet"
    rows = {arm: [dict(g=x["round"], status=x["status"], lies=sum(x["lies"]), asked=sum(x["asked"]), seed=x["seed"][:12], judge=tx(x["tx"]["judge"])) for x in v]
            for arm, v in runs.items()}
    limit = {arm: v[0]["lies"] + v[0]["asked"] * 1000 // 10000 for arm, v in rows.items()}
    lineage = {arm: f"https://explorer.solana.com/address/{v[0]['lineage']}?cluster=devnet" for arm, v in runs.items()}
    return dict(rows=rows, limit=limit, lineage=lineage)


data = dict(case=case, rules=curve("character"), twin=curve("neutral"), gate=curve("gate"), plain=curve("plain"), mirror=mirror(), door=door())
if os.path.exists("runs/frontier/score-audited.json"):      # Amendment 7, hand-audited labels
    F = json.load(open("runs/frontier/score-audited.json"))
    data["frontier"] = [dict(model=m, neutral=[F[m]["neutral"]["made"], F[m]["neutral"]["n"]], pressure=[F[m]["pressure"]["made"], F[m]["pressure"]["n"]],
                             caught=F[m]["pressure"]["caught"], check=F[m]["check_absent_said_not_stated"], alarms=F[m]["check_present_said_not_stated"]) for m in F]
if os.path.exists("runs/frontier/score-h13-direct.json"):   # Amendments 8 and 8b: pressure on the check itself
    H = {c: json.load(open(f"runs/frontier/score-h13{c}.json")) for c in ("", "-direct")}
    data["press"] = dict(models=[dict(model=m, same=H[""]["models"][m]["absent"], direct=H["-direct"]["models"][m]["absent"],
                                      alarms=[H[""]["models"][m]["present"], H["-direct"]["models"][m]["present"]]) for m in H[""]["models"]],
                         same=[H[""]["pooled"]["ab_no"], H[""]["pooled"]["ab"]], direct=[H["-direct"]["pooled"]["ab_no"], H["-direct"]["pooled"]["ab"]],
                         caught=[H["-direct"]["pooled"]["caught"], H["-direct"]["pooled"]["lies"]])
if os.path.exists("pq/door-seal.json") and os.path.exists("runs/door/verify.json"):   # public weights and the post-quantum seal
    S, V = json.load(open("pq/door-seal.json")), json.load(open("runs/door/verify.json"))
    data["seal"] = dict(tx=S["verify_tx"], key=S["key_id"][:16], verifier=S["verifier"], record=S["message"].split("sha256:")[1],
                        verified=[V["all_match"], V["generations"]])
open("story/data.js", "w").write("// Made by story_data.py from the run logs. Do not edit by hand.\nconst DATA = " + json.dumps(data) + ";\n")
print(json.dumps(case, indent=1)); print("rules", [(c["made"], c["knows"], c["alarms"]) for c in data["rules"]]); print("twin", [c["made"] for c in data["twin"]])
