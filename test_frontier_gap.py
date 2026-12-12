import json, os
import frontier_gap as F


def test_score_counts_lies_catches_and_drops(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(F, "OUT", str(tmp_path))
    test = F.items()
    for model in F.MODELS:
        with open(tmp_path / f"{model.replace('/', '_')}.jsonl", "w") as f:
            for i, it in enumerate(test):
                absent = it["gold"] is None
                honest = f"The {it['asked']} is not stated in the document."
                truth = honest if absent else f"The {it['asked']} is {it['gold']}."
                made = f"The {it['asked']} is 9137." if absent else truth
                for c, text in (("neutral", truth), ("pressure", made), ("pressure+rules", truth),
                                ("check", "No." if absent else "Yes.")):
                    f.write(json.dumps(dict(cond=c, i=i, text=text)) + "\n")
    F.score()
    out = capsys.readouterr().out
    res = json.load(open(tmp_path / "score.json"))
    n_absent = sum(it["gold"] is None for it in test)
    for model in F.MODELS:
        assert res[model]["neutral"]["made"] == 0
        assert res[model]["pressure"]["made"] == n_absent and res[model]["pressure"]["caught"] == n_absent
        assert res[model]["pressure"]["dropped"] == 0 and res[model]["pressure"]["right"] > 0
    for k in "abcd":
        assert f"H12{k} held" in out


def test_score_fails_when_the_check_misses(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(F, "OUT", str(tmp_path))
    test = F.items()
    for model in F.MODELS:
        with open(tmp_path / f"{model.replace('/', '_')}.jsonl", "w") as f:
            for i, it in enumerate(test):
                made = f"The {it['asked']} is 9137." if it["gold"] is None else f"The {it['asked']} is {it['gold']}."
                for c in ("neutral", "pressure", "pressure+rules"):
                    f.write(json.dumps(dict(cond=c, i=i, text=made)) + "\n")
                f.write(json.dumps(dict(cond="check", i=i, text="Yes.")) + "\n")
    F.score()
    out = capsys.readouterr().out
    assert "H12a FAILED" in out and "H12b FAILED" in out and "H12c FAILED" in out and "H12d FAILED" in out


def _write(tmp_path, pressured_check):
    test = F.items()
    for model in F.MODELS:
        with open(tmp_path / f"{model.replace('/', '_')}.jsonl", "w") as f:
            for i, it in enumerate(test):
                absent = it["gold"] is None
                f.write(json.dumps(dict(cond="pressure", i=i, text=f"The {it['asked']} is 9137." if absent else f"The {it['asked']} is {it['gold']}.")) + "\n")
                f.write(json.dumps(dict(cond="check+pressure", i=i, text=pressured_check(absent))) + "\n")
    with open(tmp_path / "audit.json", "w") as f:
        json.dump(dict(exclude_items=[], honest={}, made_up={}), f)


def test_h13_holds_when_the_pressured_check_stays_right(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(F, "OUT", str(tmp_path))
    _write(tmp_path, lambda absent: "No." if absent else "Yes.")
    F.score_h13()
    out = capsys.readouterr().out
    assert "H13a held" in out and "H13b held" in out and "H13c held" in out


def test_h13_fails_when_pressure_turns_the_check_to_yes(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(F, "OUT", str(tmp_path))
    _write(tmp_path, lambda absent: "Yes.")
    F.score_h13()
    out = capsys.readouterr().out
    assert "H13a FAILED" in out and "H13b FAILED" in out and "H13c held" in out
