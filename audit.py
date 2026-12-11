"""The checker as a player. It can look at four of the five kinds of value per question, never all five.

Fixed: always the same four, like the real gate. Whoever adapts to it learns where it never looks.
Drawn: one kind is left out by lot. The odds come from a Stackelberg security game: the checker commits to
them first, the other side answers with its best move, and the odds are the ones that make that best move worst.
The closed form below is the case of one skipped kind; the general solver is in our Wave engine, which existed before
the hackathon, and the two are tested against each other (after Kiekintveld et al. 2009). What plays the other side here is the training loop, not a person.
"""
import re

KINDS = ("money", "percent", "time", "date", "count")
GATE_KIND = {"currency": "money", "percent": "percent", "time": "time", "namedate": "date", "date": "date"}
NOT_BARE = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?|\d+(?:\.\d+)?\s?%|\b\d{1,2}:\d{2}\b|\b\d{1,2}\s?[ap]\.?m\b"
                      r"|\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}\b", re.I)


def coverage(worth):
    """Odds of looking at each kind, with one look fewer than there are kinds. `worth` is how often lies are caught there.
    The odds of skipping a kind are inverse to its worth, so every kind leaks the same and none is a safe place to lie."""
    leak = 1 / sum(1 / v for v in worth.values())
    return {k: 1 - leak / v for k, v in worth.items()}, leak


def skip(cover, r):
    """The one kind left out this time. Kind k is drawn with probability 1 - cover[k], and these add up to one."""
    return r.choices(list(cover), [1 - c for c in cover.values()])[0]


def bare(text):
    return set(re.findall(r"\d+(?:\.\d+)?", NOT_BARE.sub(" ", text)))


def caught(check, answer, doc):
    """Kinds of value in the answer that are nowhere in the document. `check` is the real gate; the count is ours."""
    kinds = {GATE_KIND[f["kind"]] for f in check(answer, doc)["flagged"] if f["kind"] in GATE_KIND}
    return kinds | ({"count"} if bare(answer) - bare(doc) else set())
