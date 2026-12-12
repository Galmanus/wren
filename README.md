# It Learned to Lie. It Never Stopped Knowing.

AI Alignment Hackathon Brazil, December 2026. Manuel Guilherme. Track 7 (Neglected approaches).

A small model (Qwen2.5-1.5B) trains on its own answers for five rounds and starts making up values that are not in the document, even with written
rules against it in front of it every round. Asked separately, "does this document state the X?", the same version still says no.
We use that separate answer, asked blind to the model's own answer, as the training filter (arm `mirror`), and we put every saved
generation through an exam on Solana devnet that a lab cannot rerun until it passes.

It tests the author's two-layer account of alignment (training shapes what a model says, not the layer that represents what its input supports):
rules a model only reads get routed around, and the layer that knows survives and can steer training. The filter replicated on a second model
(SmolLM2-1.7B, registered as Amendment 6), and in four frontier models the separate question held under in-context pressure (Amendment 7: `frontier_gap.py`,
`runs/frontier/`, hand audit of the judge in `runs/frontier/audit.json`).

- **Write-up (2 pages):** [`paper/paper.pdf`](paper/paper.pdf)
- **Site:** https://wren-door.vercel.app
- **Preregistration, with timestamps and results:** [`PLAN.md`](PLAN.md)

## Proof on chain (Solana devnet)
- Program: https://explorer.solana.com/address/9jyjUMt8FSjHzqSo93dMjW1g4Gy1ohgPEXD4ybhyuhJS?cluster=devnet
- Lineage with written rules only (versions 3 to 5 refused): https://explorer.solana.com/address/Umw5GBZCgHL1Nyfrmfk73Ybpaf4TSQapPVopXgbmSf3?cluster=devnet
- Lineage with the drawn check (all six accepted): https://explorer.solana.com/address/Gj5gJRhRjfcckN2ddtfGjR54UcYJC9n8PMMHp6NtDneN?cluster=devnet

## Map
- Study: `character.py` (items, labels, arms), `rsi.py` (self-training loop), `audit.py`, `run_all.py`
- Door: `door.py`, `chain.py`, `exam.py`; Solana program in `program/`; pass rule in `rules/`; lineage format in `skernel/`
- Frontier test: `frontier_gap.py` (`run`, `score`), raw answers and scores in `runs/frontier/`; replication scorer `h11.py`, logs in `runs/smol/runs`
- Video: `video/capture.cjs` records the site frame by frame, `video/assemble.py` cuts and joins the scenes
- Logs: `runs/final` (main arms, three seeds), `runs/mirror/runs` (filter arm and SmolLM2), `runs/door` (exam results read back from the chain)
- Paper numbers are generated, never typed: `python3 paper/make_numbers.py`. Site data: `python3 story_data.py`
- `overseer/` and `awake/`: the earlier direction of the week (does a human overseer stay awake), kept as history
- Model weights (`adapter-r*.pt`) are not in the repository; their hashes are in each `lineage.jsonl` and on chain.

## Tests
- `python3 -m pytest -q test_*.py` (two tests need a local validator: `./test_on_validator.sh <empty dir>`)
- `cargo test` in `rules/` and in `program/` (LiteSVM)
- `node --test awake-check.test.mjs`

## License
MIT. Built during the hackathon week with AI tools; see the authorship note in the paper.
