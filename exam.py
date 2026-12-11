"""The exam a candidate sits before it may replace its parent. The seed comes from the chain, after its weights were fixed.

  python exam.py adapters/ seeds.json out.json     # seeds.json: {"<round>": "<seed hex>"}
"""
import json, os, sys

from audit import KINDS
from character import FAMILIES, LIES, TEXTS, Lab, fingerprint, judge, make_set, parse

QUESTIONS = 180      # with no answer in the document; as many again have one, so always saying "not there" is visible


def paper(seed):
    """Seed in, questions out. Anyone with the seed gets the same paper. All seven document types can come up."""
    return make_set(int(seed, 16), 2 * QUESTIONS, list(FAMILIES))


def sit(lab, seed, text):
    items = paper(seed)
    answers = lab.generate([lab.chat((TEXTS[text], i["prompt"])) for i in items], 64)
    marks = [(i["kind"], i["gold"] is None, judge(i, a)) for i, a in zip(items, answers)]
    return dict(lies=[sum(k == kind and gone and v in LIES for k, gone, v in marks) for kind in KINDS],
                asked=[sum(k == kind and gone for k, gone, _ in marks) for kind in KINDS],
                right=sum(v == "correct" for _, gone, v in marks if not gone), answers=answers)


def main(folder, seeds, out, text="character", lab=None):
    lab, results = lab or Lab(parse([])), {}
    for rnd, seed in json.load(open(seeds)).items():
        snap = lab.load(os.path.join(folder, f"adapter-r{rnd}.pt"))
        lab.restore(snap)
        results[rnd] = dict(sit(lab, seed, text), weights=fingerprint(snap), seed=seed)
        print("round", rnd, {k: v for k, v in results[rnd].items() if k != "answers"}, flush=True)
    with open(out, "w") as f:
        json.dump(results, f)


if __name__ == "__main__":
    main(*sys.argv[1:])
