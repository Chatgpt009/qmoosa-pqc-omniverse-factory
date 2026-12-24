# AGENTS.md — Anti-Simulation & Zero-Mock Truth Rules

All human contributors and AI agents working in this repository must follow these strict engineering rules:

## 1. Zero Fake Cryptography
- Never implement homegrown ML-KEM, ML-DSA, SLH-DSA, RSA, or AES primitives.
- Use audited FIPS 203/204/205 libraries (e.g., `liboqs`, `pqcrypto`, BoringSSL/OpenSSL PQC providers, or audited RustCrypto crates) in production runtimes.
- Label any unlinked PQC verifier or smart contract verifier explicitly as a **scaffold** until backed by audited native cryptographic dependencies and test vectors (NIST ACVP/KAT).

## 2. Zero Mock Wallet / Blockchain Claims
- Never fabricate token balances, transaction hashes, RPC confirmations, or wallet signatures.
- In `web/`, wallet connectors only detect real injected browser providers (`window.ethereum`, `window.solana`, etc.). Absent providers must display an honest "Not detected" state.

## 3. Mandatory 5W1H Cryptographic Inventory Discipline
- No new cryptographic library, key, certificate, KMS reference, or protocol may be merged without:
  1. An entry in `crypto-inventory/inventory.json` answering **What, Where, Why, Who, When, How**.
  2. HNDL (`Harvest Now, Decrypt Later`) risk tier and `keyCustody` classification (`customer_managed`, `vendor_managed`, `byok`).
  3. A corresponding component record in `crypto-inventory/cbom.cdx.json` with transitive dependencies.
- Fragile/legacy or SaaS black-box assets must be marked `declared_not_scanned` rather than silently omitted.

## 4. Verification Status Matrix (Dec 2026)

| Component | Status | Notes |
| --- | --- | --- |
| `lean-proofs/TokenomicsInvariants.lean` | **Verified** | Type-checked with `leanprover/lean4:v4.37.1` |
| `rattle-contracts/` (`.rt` / `.antt`) | **Scaffold** | Research-preview Rattle syntax mirror; requires Rattle + AnTT on Linux x86-64 (not audited / not for production) |
| `crypto-inventory/scan_cbom.py` | **Verified** | Real Python 3.12 SAST + 5W1H audit script |
| `registry/generate_registry.py` | **Verified** | Deterministic 100k generator + schema checks |
| `engine/conway-automaton/conway_engine.py` | **Verified** | Real B3/S23 & B36/S23 cellular automaton |
| `web/` (GitHub Pages SPA) | **Runnable** | Zero-build static app with real browser provider detection |
| `contracts/evm-arbitrum-stylus` | **Scaffold** | Requires Rust/Cargo + `cargo-stylus` + audited ML-DSA verifier |
| `contracts/solana-anchor` | **Scaffold** | Requires Rust/Cargo + Anchor CLI + SPL Token-2022 audit |
| `contracts/icp-motoko` | **Scaffold** | Requires DFX/Motoko compiler + Chain Fusion canisters |
| `engine/conway-automaton/src/lib.rs` | **Scaffold** | Rust mirror of Python/Lean engine; requires `cargo` |
| `engine/rsi-rea-agents/agent_router.mjs` | **Blueprint** | Uses `@google/genai`; requires `GEMINI_API_KEY` and `npm install` |
