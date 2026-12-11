#!/usr/bin/env bash
# Builds the Rust that runs in the page: rules/ and web/ become site/skernel.wasm
set -euo pipefail
cd "$(dirname "$0")/web"
cargo build --release --target wasm32-unknown-unknown "$@"
cp target/wasm32-unknown-unknown/release/skernel_web.wasm ../site/skernel.wasm
