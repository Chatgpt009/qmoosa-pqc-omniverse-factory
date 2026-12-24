# Rattle (`.rt`) & AnTT (`.antt`) Integration

This directory integrates **Anthropic's Rattle** — a Rust-like, dependently-typed systems programming language with `#[total]`, `requires`, and `ensures` contracts checked by the **AnTT** cubical proof assistant (`github.com/anthropics/rattle`).

## Honest Status Notice (Zero Fake Verification)
- **Research Preview Only:** Rattle is released by Anthropic as an unmaintained Apache-2.0 research preview and is **not security-audited or intended for production use**.
- **Toolchain Availability:** `rattle` / `rattlec` / `antt` are **not installed** on this Windows host (Rattle targets x86-64 Linux). Therefore, files in this directory are **scaffolds (unverified by `rattlec`)**.
- **Active Verified Source of Truth:** All 7 matching theorems are **machine-checked and verified live** with **Lean 4.37.1** in [`../lean-proofs/TokenomicsInvariants.lean`](../lean-proofs/TokenomicsInvariants.lean).

## Files
- [`src/tokenomics.rt`](./src/tokenomics.rt) — `mint_epoch` & `burn_tokens` contracts (mirrors Lean Theorems 1–4)
- [`src/migration_gate.rt`](./src/migration_gate.rt) — 5W1H + CBOM PQC migration gate contract (mirrors Lean Theorems 5–7)
- [`specs/tokenomics.antt`](./specs/tokenomics.antt) — Companion AnTT proof-obligation spec stub
