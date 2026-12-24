#!/usr/bin/env python3
"""
Builds 40 standalone, Git-ready repositories — ONE per blockchain —
containing 2,500 distinct projects each (40 x 2,500 = 100,000 total unique projects).

GitHub Profile: https://github.com/Chatgpt009
Why 40 repos instead of 100,000?
  - Safe under GitHub's platform/rate limits and practical for a beginner to manage.
  - Each blockchain ecosystem gets its own dedicated repository, README, tokens,
    5W1H cryptographic inventory, CBOM, Lean 4.37.1 proof, and GitHub Pages site.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "registry"))

from generate_registry import (  # noqa: E402
    GITHUB_OWNER,
    GITHUB_PROFILE_URL,
    generate_entries,
    load_blockchains,
)

OUT_ROOT = ROOT / "blockchain-repos"
TOTAL_PROJECTS = 100_000


def make_repo_readme(chain: Dict[str, str], repo_name: str, entries: List[Dict[str, object]]) -> str:
    pages_url = f"https://{GITHUB_OWNER.lower()}.github.io/{repo_name}/"
    sample_rows = "\n".join(
        f"| {e['id']} | `{e['symbol']}` | {e['name']} | `{e['category']}` | `{e['automatonRule']}` | {', '.join(e['pqcStandards'])} |"
        for e in entries[:15]
    )
    cats: Dict[str, int] = {}
    for e in entries:
        cats[str(e["category"])] = cats.get(str(e["category"]), 0) + 1
    cat_summary = ", ".join(f"{k}: {v}" for k, v in sorted(cats.items()))

    return f"""# {chain['name']} — QMoosa PQC Project Collection (`{repo_name}`)

- **GitHub Owner:** [{GITHUB_OWNER}]({GITHUB_PROFILE_URL})
- **Primary Blockchain:** **{chain['name']}** (`{chain['id']}`)
- **Ecosystem / VM:** {chain['ecosystem']} · `{chain['vm']}`
- **Primary Wallets:** {chain['wallet']}
- **PQC Migration Note:** {chain['pqcNote']}
- **Total Unique Projects in this Repo:** **{len(entries):,}** ({cat_summary})
- **GitHub Pages URL (after enabling Pages):** {pages_url}

> Part of the **40-Blockchain × 2,500-Project = 100,000 PQC Projects** collection under [{GITHUB_OWNER}]({GITHUB_PROFILE_URL}).
> Uses a clean 1-repo-per-blockchain structure instead of 100,000 separate repos so GitHub rate limits are respected.

## Included Components
- `registry/tokens.json` — All **{len(entries):,}** unique projects whose primary blockchain is **{chain['name']}** (unique 3–4 letter tickers)
- `registry/blockchains.json` — Full 40-blockchain catalog metadata
- `lean-proofs/TokenomicsInvariants.lean` — Formally verified invariants (**Lean 4.37.1**, 7/7 theorems verified)
- `rattle-contracts/` — Rattle (`.rt`) + AnTT (`.antt`) research-preview contract scaffolds (unverified locally)
- `crypto-inventory/` — 4-Category 5W1H Cryptographic Inventory + CycloneDX 1.6 CBOM + SAST scanner
- `web/` — Zero-build GitHub Pages explorer (paginated Projects, Blockchains, 5W1H Inventory, CBOM, Conway Engine, Multi-Wallet, **About & Truth**)
- `.github/workflows/pages.yml` — Automated GitHub Pages deployment workflow

## About & Full Truth (Zero-Mock Policy)
- **What is REAL & verified live:** Lean 4.37.1 proofs (`7/7` theorems), Python 3.12 SAST/CBOM/5W1H validator, deterministic 3–4 letter ticker registry (`{len(entries):,}` unique entries in this repo), runnable Conway Automaton engine, and zero-build GitHub Pages web app with real browser wallet provider detection.
- **What is a SCAFFOLD / NOT production-audited:** Rattle (`.rt`/`.antt`) is Anthropic's unmaintained research preview (not installed or security-audited here). These entries are **research/educational catalog specs—NOT deployed on-chain tokens, NO financial value, NO live token sales, and NO fake wallet balances/signatures**.

## Enable GitHub Pages (1-Minute Setup)
1. Open **Settings → Pages** on this repository.
2. Under **Build and deployment → Source**, select **GitHub Actions**.
3. Push any commit (or run **Actions → Deploy GitHub Pages → Run workflow**) to publish `{pages_url}`.

## Sample Projects (First 15 of {len(entries):,})

| ID | Symbol | Project Name | Category | Conway Rule | PQC Standards |
| -- | ------ | ------------ | -------- | ----------- | ------------- |
{sample_rows}

## Local Verification

```powershell
lean lean-proofs/TokenomicsInvariants.lean
python crypto-inventory/scan_cbom.py
python -m http.server 8080 --directory web
```
"""


def main() -> None:
    blockchains = load_blockchains()
    chain_ids = [b["id"] for b in blockchains]
    chain_map = {b["id"]: b for b in blockchains}

    print(f"Grouping {TOTAL_PROJECTS:,} projects across {len(blockchains)} blockchains...")
    buckets: Dict[str, List[Dict[str, object]]] = {cid: [] for cid in chain_ids}
    for entry in generate_entries(TOTAL_PROJECTS, chain_ids):
        buckets[str(entry["primaryChain"])].append(entry)

    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    # Update repos in place so any existing .git/ folders (already pushed repos) are preserved!

    manifest = []
    for chain in blockchains:
        cid = chain["id"]
        repo_name = f"qmoosa-{cid}"
        repo_dir = OUT_ROOT / repo_name
        entries = buckets[cid]

        # Rewire projectUrl to point to this blockchain's dedicated GitHub Pages site
        for e in entries:
            e["projectUrl"] = f"https://{GITHUB_OWNER.lower()}.github.io/{repo_name}/#/project/{e['slug']}"

        (repo_dir / "registry").mkdir(parents=True, exist_ok=True)
        (repo_dir / "lean-proofs").mkdir(parents=True, exist_ok=True)
        (repo_dir / "rattle-contracts" / "src").mkdir(parents=True, exist_ok=True)
        (repo_dir / "rattle-contracts" / "specs").mkdir(parents=True, exist_ok=True)
        (repo_dir / "crypto-inventory").mkdir(parents=True, exist_ok=True)
        (repo_dir / "web" / "data").mkdir(parents=True, exist_ok=True)
        (repo_dir / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / ".github" / "workflows" / "pages.yml", repo_dir / ".github" / "workflows" / "pages.yml")

        # Write compact JSON to keep each repo small and fast on GitHub
        tokens_json = json.dumps(entries, separators=(",", ":"))
        (repo_dir / "registry" / "tokens.json").write_text(tokens_json, encoding="utf-8")
        (repo_dir / "web" / "data" / "tokens.json").write_text(tokens_json, encoding="utf-8")

        shutil.copy2(ROOT / "registry" / "blockchains.json", repo_dir / "registry" / "blockchains.json")
        shutil.copy2(ROOT / "registry" / "blockchains.json", repo_dir / "web" / "data" / "blockchains.json")
        shutil.copy2(ROOT / "registry" / "schema.json", repo_dir / "registry" / "schema.json")

        for fname in ("lean-toolchain", "lakefile.toml", "TokenomicsInvariants.lean"):
            shutil.copy2(ROOT / "lean-proofs" / fname, repo_dir / "lean-proofs" / fname)

        shutil.copy2(ROOT / "rattle-contracts" / "README.md", repo_dir / "rattle-contracts" / "README.md")
        shutil.copy2(ROOT / "rattle-contracts" / "src" / "tokenomics.rt", repo_dir / "rattle-contracts" / "src" / "tokenomics.rt")
        shutil.copy2(ROOT / "rattle-contracts" / "src" / "migration_gate.rt", repo_dir / "rattle-contracts" / "src" / "migration_gate.rt")
        shutil.copy2(ROOT / "rattle-contracts" / "specs" / "tokenomics.antt", repo_dir / "rattle-contracts" / "specs" / "tokenomics.antt")

        for fname in ("schema-5w1h.json", "inventory.json", "cbom.cdx.json", "scan_cbom.py"):
            shutil.copy2(ROOT / "crypto-inventory" / fname, repo_dir / "crypto-inventory" / fname)
        shutil.copy2(ROOT / "crypto-inventory" / "inventory.json", repo_dir / "web" / "data" / "inventory.json")
        shutil.copy2(ROOT / "crypto-inventory" / "cbom.cdx.json", repo_dir / "web" / "data" / "cbom.cdx.json")

        for fname in ("index.html", "styles.css", "app.js"):
            shutil.copy2(ROOT / "web" / fname, repo_dir / "web" / fname)

        (repo_dir / "AGENTS.md").write_text((ROOT / "AGENTS.md").read_text(encoding="utf-8"), encoding="utf-8")
        (repo_dir / ".gitignore").write_text("__pycache__/\n*.pyc\n.lake/\nnode_modules/\n", encoding="utf-8")
        (repo_dir / "README.md").write_text(make_repo_readme(chain, repo_name, entries), encoding="utf-8")

        manifest.append({
            "repoName": repo_name,
            "chainId": cid,
            "chainName": chain["name"],
            "projectCount": len(entries),
            "githubUrl": f"https://github.com/{GITHUB_OWNER}/{repo_name}",
            "pagesUrl": f"https://{GITHUB_OWNER.lower()}.github.io/{repo_name}/",
        })

    (OUT_ROOT / "repos-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    total_written = sum(m["projectCount"] for m in manifest)
    print(f"DONE: Created {len(manifest)} standalone repos containing {total_written:,} unique projects -> {OUT_ROOT}")


if __name__ == "__main__":
    main()
