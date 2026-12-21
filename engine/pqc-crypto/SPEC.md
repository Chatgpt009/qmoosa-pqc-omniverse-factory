# PQC Cryptography Specification (Zero Homegrown Crypto)

This project aligns its target architecture with the **NIST Post-Quantum Cryptography standards** and strictly forbids custom/unreviewed cryptographic implementations.

| Standard | Algorithm | Role in Factory | Recommended Library Binding |
| --- | --- | --- | --- |
| **FIPS 203** | `ML-KEM-768` / `ML-KEM-1024` | Key encapsulation for RPC/API relayer transit & hybrid backups | `liboqs`, OpenSSL 3.5+ PQC, or `pqcrypto-mlkem` |
| **FIPS 204** | `ML-DSA-65` / `ML-DSA-87` | Epoch mint authorization & governance signatures | `liboqs`, `pqcrypto-mldsa`, or audited Bouncy Castle PQC |
| **FIPS 205** | `SLH-DSA` | Stateless hash-based archival & root-of-trust signatures | `liboqs` or audited FIPS 205 provider |
| Symmetric / Hash | `AES-256-GCM`, `SHA-256` | At-rest encryption & Conway automaton entropy commitment | OS KMS / `stdlib hashlib` / Web Crypto `SubtleCrypto` |

## HNDL Migration Rules
1. **Hybrid First**: During wallet/TLS transition, pair classical algorithms (`X25519`, `Ed25519`, `ECDSA`) with PQC (`ML-KEM-768`, `ML-DSA-65`).
2. **Inventory Before Migration**: Track every key, cert, library, protocol, HSM, and SaaS dependency in `crypto-inventory/inventory.json` (5W1H) and `crypto-inventory/cbom.cdx.json`.
3. **Formal Gate**: An asset only reaches `quantumSafe` once all 6 `5W1H` fields are populated, a CBOM is attached, and `unmitigatedQuantumVulnCount == 0` (proven in `lean-proofs/TokenomicsInvariants.lean`).
