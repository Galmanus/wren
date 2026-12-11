# It Learned to Lie. It Never Stopped Knowing.

AI Alignment Hackathon Brazil, December 2026. Manuel Guilherme. Track 7 (Neglected approaches).

A small model (Qwen2.5-1.5B) trains on its own answers for five rounds and starts making up values that are not in the document, even with written
rules against it in front of it every round. Asked separately, "does this document state the X?", the same version still says no.
We use that separate answer, asked blind to the model's own answer, as the training filter (arm `mirror`), and we put every saved
generation through an exam on Solana devnet that a lab cannot rerun until it passes.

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
