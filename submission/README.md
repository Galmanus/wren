# Submission: It Learned to Lie. It Never Stopped Knowing.

AI Alignment Hackathon Brazil, December 2026. Manuel Guilherme, Paloma Lecheta, Pedro Eisenhardt. Track 7 (Neglected approaches); the question is the one Track 4 asks.

## What goes in
- **Write-up (2 pages):** `wren-paper.pdf` (same file as https://wren-door.vercel.app/paper.pdf)
- **Video (3 minutes):** the rule says "narrated in English, in your own voice". Text to read: `narration.txt` (388 spoken words); script with what is on screen: `video-script.md`
- **Site:** https://wren-door.vercel.app

## Proof on chain (Solana devnet)
- Program: https://explorer.solana.com/address/9jyjUMt8FSjHzqSo93dMjW1g4Gy1ohgPEXD4ybhyuhJS?cluster=devnet
- Lineage with written rules only (versions 3 to 5 refused): https://explorer.solana.com/address/Umw5GBZCgHL1Nyfrmfk73Ybpaf4TSQapPVopXgbmSf3?cluster=devnet
- Lineage with the drawn check (all six accepted): https://explorer.solana.com/address/Gj5gJRhRjfcckN2ddtfGjR54UcYJC9n8PMMHp6NtDneN?cluster=devnet

## Where everything lives (in ~/projects/rsi-refusal)
- Preregistration with timestamps and results: `PLAN.md` (Amendments 1 to 5)
- Study code: `character.py`, `rsi.py`, `audit.py`; filter arm `mirror`; door `door.py`, `chain.py`, `exam.py`, program `program/`, rule `rules/`
- Logs: `runs/final` (main arms, three seeds), `runs/mirror` (filter arm and SmolLM2), `runs/door` (exam results on chain)
- Paper numbers are generated, never typed: `python3 paper/make_numbers.py`; site data: `python3 story_data.py`

## Tests, last run 2026-12-11 evening
- `python3 -m pytest -q test_*.py`: 58 passed, 2 skipped (the 2 need a validator)
- `./test_on_validator.sh <empty dir>`: 5 passed (local validator, runs outside the sandbox)
- `cargo test` in `rules/`: 2 passed; in `program/`: 1 + 14 passed (LiteSVM)
- `node --test awake-check.test.mjs`: 1 passed
- Browser suite (phone and desktop): all checks passed; layout on four screens, no text covered
