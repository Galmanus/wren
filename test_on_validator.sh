#!/usr/bin/env bash
# Runs the chain tests against a throwaway validator on this machine. Nothing reaches a public network.
# usage: ./test_on_validator.sh <new empty work dir>
set -u
W=${1:?work dir}; ID=9jyjUMt8FSjHzqSo93dMjW1g4Gy1ohgPEXD4ybhyuhJS; URL=http://127.0.0.1:8899
export PATH=$PATH:~/.local/share/solana/install/active_release/bin
mkdir -p "$W/door"; for n in author examiner door/author door/examiner; do solana-keygen new --no-bip39-passphrase -s -o "$W/$n.json" >/dev/null; done
solana-test-validator -r --ledger "$W/ledger" --limit-ledger-size 10000 --bpf-program $ID program/target/deploy-v3/skernel.so > "$W/val.log" 2>&1 &
V=$!; trap 'kill $V 2>/dev/null' EXIT
for _ in $(seq 60); do solana -u $URL slot >/dev/null 2>&1 && break; sleep 1; done
for n in author examiner door/author door/examiner; do solana -u $URL airdrop 5 "$(solana-keygen pubkey "$W/$n.json")" | tail -1; done
SKERNEL_RPC=$URL SKERNEL_KEYS=$W python3 -m pytest -q test_chain.py -W ignore
