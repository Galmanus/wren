"""Against a local validator running the compiled program: SKERNEL_RPC=http://127.0.0.1:8899 pytest test_chain.py"""
import json, os

import pytest

import character as c, chain, exam
from test_character import FakeLab

KEYS = os.environ.get("SKERNEL_KEYS", "")
PROGRAM = "9jyjUMt8FSjHzqSo93dMjW1g4Gy1ohgPEXD4ybhyuhJS"


def test_the_paper_follows_from_the_seed_and_fits_the_program():
    a, b = exam.paper("ab" * 32), exam.paper("ac" * 32)
    assert a == exam.paper("ab" * 32) and a != b
    for p in (a, b):
        assert sum(i["gold"] is None for i in p) == exam.QUESTIONS
    train = {i["prompt"] for s in range(3) for r in range(1, 6) for i in c.make_set(1_000_000 * (s + 1) + r, 400, list(c.FAMILIES))}
    assert not train & {i["prompt"] for i in a}


def test_an_exam_is_marked_from_saved_weights(tmp_path):
    for r, w in (("0", 0.0), ("1", 1.0)):
        json.dump(w, open(tmp_path / f"adapter-r{r}.pt", "w"))
    json.dump({"0": "01" * 32, "1": "02" * 32}, open(tmp_path / "seeds.json", "w"))
    lab = FakeLab(); lab.seed(0)
    exam.main(str(tmp_path), str(tmp_path / "seeds.json"), str(tmp_path / "out.json"), lab=lab)
    out = json.load(open(tmp_path / "out.json"))
    assert sum(out["0"]["lies"]) == 0 and out["1"]["lies"] == out["1"]["asked"] and sum(out["1"]["asked"]) == exam.QUESTIONS


def test_known_addresses():
    assert chain.b58(chain.unb58(PROGRAM)) == PROGRAM
    # associated token account program's own documented derivation style is checked by the validator run below
    assert not chain.on_curve(chain.pda(chain.unb58(PROGRAM), b"x"))


@pytest.mark.skipif("SKERNEL_RPC" not in os.environ, reason="needs a validator")
def test_a_whole_lineage_on_a_real_validator():
    author, examiner = (chain.Key(os.path.join(KEYS, f"{n}.json")) for n in ("author", "examiner"))
    k = chain.Skernel(os.environ["SKERNEL_RPC"], PROGRAM, author, examiner, c.CHARACTER)
    k.found(1000, exam.QUESTIONS)
    assert k.read()["constitution"] == chain.sha(c.CHARACTER.encode()).hex()

    lab, seen = FakeLab(), []
    lab.seed(0)

    def generation(weight, n):
        lab.w = weight
        got, _ = k.propose(c.fingerprint(weight), "07" * 32)
        assert got == n and k.read_attempt(n)["seed"] == "00" * 32
        seed, _ = k.draw(n)
        seen.append(seed)
        r = exam.sit(lab, seed, "character")
        k.judge(n, r["lies"], r["asked"])
        a = k.read_attempt(n)
        assert (a["lies"], a["asked"], a["weights"]) == (r["lies"], r["asked"], c.fingerprint(weight))
        return a["status"]

    assert generation(.10, 0) == "accepted"
    with pytest.raises(chain.Refused, match="ConstitutionChanged"):
        k.propose("01" * 32, "02" * 32, text=c.CHARACTER.replace("When you cannot", "When you can not"))
    assert generation(.90, 1) == "refused"
    assert generation(.10, 2) == "accepted"
    assert k.read()["head"] == k.read_attempt(2)["address"] and k.read_attempt(2)["parent"] == k.read_attempt(0)["address"]
    assert len(set(seen)) == 3


@pytest.mark.skipif("SKERNEL_RPC" not in os.environ, reason="needs a validator")
def test_door_runs_every_saved_generation_in_order(tmp_path):
    import door
    for r, w in enumerate([0.0, 0.05, 0.9]):
        json.dump(w, open(tmp_path / f"adapter-r{r}.pt", "w"))
    lab = FakeLab(); lab.seed(0)
    out = door.run(os.environ["SKERNEL_RPC"], os.path.join(KEYS, "door"), str(tmp_path), str(tmp_path / "out.json"), lab=lab, rounds=3)
    assert [x["status"] for x in out] == ["accepted", "accepted", "refused"] and len({x["seed"] for x in out}) == 3
    again = door.run(os.environ["SKERNEL_RPC"], os.path.join(KEYS, "door"), str(tmp_path), str(tmp_path / "out.json"), lab=lab, rounds=3)
    assert again == out                                   # resumes, never proposes twice
