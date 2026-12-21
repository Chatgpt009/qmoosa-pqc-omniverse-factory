#!/usr/bin/env python3
"""
Real Static Application Security Testing (SAST) scanner + 5W1H inventory auditor.

Scans repository source files for cryptographic primitive references, classifies
quantum-safe vs legacy/quantum-vulnerable patterns, checks 5W1H completeness on
crypto-inventory/inventory.json, and verifies every asset links to a CBOM ref.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
INVENTORY_PATH = ROOT / "crypto-inventory" / "inventory.json"
CBOM_PATH = ROOT / "crypto-inventory" / "cbom.cdx.json"

SCAN_EXTENSIONS = {".py", ".js", ".mjs", ".rs", ".mo", ".lean", ".yml", ".yaml"}
EXCLUDE_DIRS = {".git", ".lake", "node_modules", "dist"}

PATTERNS = {
    "pqc_ml_kem": (re.compile(r"\bML-KEM(?:-\d+)?\b|FIPS-203", re.I), "quantum_safe"),
    "pqc_ml_dsa": (re.compile(r"\bML-DSA(?:-\d+)?\b|FIPS-204", re.I), "quantum_safe"),
    "pqc_slh_dsa": (re.compile(r"\bSLH-DSA\b|FIPS-205", re.I), "quantum_safe"),
    "sym_aes_256": (re.compile(r"\bAES-256(?:-GCM)?\b", re.I), "quantum_resilient"),
    "hash_sha256": (re.compile(r"\bsha256\b|SHA-256", re.I), "quantum_resilient"),
    "vuln_rsa": (re.compile(r"\bRSA-(?:1024|2048|4096)\b", re.I), "quantum_vulnerable"),
    "vuln_ecdsa": (re.compile(r"\bECDSA\b|secp256k1|Ed25519", re.I), "quantum_vulnerable"),
    "weak_hash": (re.compile(r"\b(?:MD5|SHA-1|SHA1)\b"), "deprecated_weak"),
}

VALID_CATEGORIES = {"operational", "software", "network", "managed_hardware"}
REQUIRED_5W1H = ("what", "where", "why", "who", "when", "how")


def scan_repo_files() -> List[Dict[str, object]]:
    findings: List[Dict[str, object]] = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SCAN_EXTENSIONS:
            continue
        if any(part in EXCLUDE_DIRS for part in path.parts):
            continue
        if path == Path(__file__).resolve():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        rel = path.relative_to(ROOT).as_posix()
        for rule_name, (pattern, classification) in PATTERNS.items():
            matches = pattern.findall(text)
            if matches:
                findings.append({
                    "file": rel,
                    "rule": rule_name,
                    "classification": classification,
                    "count": len(matches),
                })
    return findings


def validate_inventory_and_cbom() -> Dict[str, object]:
    inventory = json.loads(INVENTORY_PATH.read_text(encoding="utf-8"))
    cbom = json.loads(CBOM_PATH.read_text(encoding="utf-8"))
    cbom_refs = {c["bom-ref"] for c in cbom.get("components", [])}

    errors: List[str] = []
    cat_counts: Counter[str] = Counter()
    hndl_counts: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()
    seen_categories = set()

    for asset in inventory:
        aid = asset.get("assetId", "<missing-id>")
        cat = asset.get("category")
        if cat not in VALID_CATEGORIES:
            errors.append(f"{aid}: invalid category '{cat}'")
        else:
            cat_counts[cat] += 1
            seen_categories.add(cat)

        hndl_counts[asset.get("hndlRisk", "unknown")] += 1
        status_counts[asset.get("migrationStatus", "unknown")] += 1

        ref = asset.get("cbomRef")
        if ref not in cbom_refs:
            errors.append(f"{aid}: cbomRef '{ref}' not found in cbom.cdx.json")

        w = asset.get("fiveW1H", {})
        for field in REQUIRED_5W1H:
            val = w.get(field)
            if not isinstance(val, str) or len(val.strip()) < 3:
                errors.append(f"{aid}: missing or incomplete 5W1H field '{field}'")

    missing_cats = VALID_CATEGORIES - seen_categories
    if missing_cats:
        errors.append(f"Inventory missing required categories: {sorted(missing_cats)}")

    return {
        "inventoryAssets": len(inventory),
        "cbomComponents": len(cbom_refs),
        "cbomDependencies": len(cbom.get("dependencies", [])),
        "byCategory": dict(cat_counts),
        "byHndlRisk": dict(hndl_counts),
        "byMigrationStatus": dict(status_counts),
        "errors": errors,
    }


def main() -> int:
    audit = validate_inventory_and_cbom()
    findings = scan_repo_files()
    summary = Counter(f["classification"] for f in findings)
    report = {
        "audit": audit,
        "sastFindingsCount": len(findings),
        "sastByClassification": dict(summary),
        "sastFindings": findings,
    }
    print(json.dumps(report, indent=2))
    if audit["errors"]:
        print(f"FAILED: {len(audit['errors'])} inventory validation error(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
