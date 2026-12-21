#!/usr/bin/env python3
"""
Deterministic 100,000-entry PQC Token Registry Generator (40 Target Blockchains).

GitHub Profile: https://github.com/Chatgpt009
Avoids creating 100,000 separate GitHub repositories (which triggers API rate limits)
by assigning each project its OWN distinct primaryChain + multi-chain set from
registry/blockchains.json, outputting JSONL, sharded JSON, and optional per-project READMEs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Dict, Iterator, List

ROOT = Path(__file__).resolve().parent.parent
BLOCKCHAINS_PATH = ROOT / "registry" / "blockchains.json"
GITHUB_OWNER = "Chatgpt009"
GITHUB_PROFILE_URL = f"https://github.com/{GITHUB_OWNER}"
PAGES_BASE_URL = f"https://{GITHUB_OWNER.lower()}.github.io/qmoosa-pqc-omniverse-factory"

SCIENTISTS = [
    "Noether", "Einstein", "Lovelace", "Ramanujan", "Turing", "Curie", "Maxwell",
    "Euler", "Gauss", "Faraday", "Tesla", "Bohr", "Feynman", "Dirac", "Heisenberg",
    "Planck", "Al-Khwarizmi", "Ibn-al-Haytham", "Aryabhata", "Brahmagupta", "Hypatia",
    "Kepler", "Newton", "Galileo", "Darwin", "Pasteur", "Mendel", "Shannon", "Von-Neumann",
    "Godel", "Hilbert", "Lagrange", "Laplace", "Fourier", "Bernoulli", "Cantor", "Riemann",
    "Bose", "Chandrasekhar", "Meitner", "Franklin", "Goodall", "Hopper", "Lamport",
]

THEOLOGIANS = [
    "Aquinas", "Al-Ghazali", "Shankaracharya", "Maimonides", "Rumi", "Augustine",
    "Ibn-Arabi", "Ramanuja", "Madhvacharya", "Nagarjuna", "Confucius", "Laozi",
    "Erasmus", "Calvin", "Luther", "Origen", "Anselm", "Kierkegaard", "Tillich",
    "Al-Farabi", "Avicenna", "Kabir", "Nanak", "Tulsidas", "Patanjali", "Vasubandhu",
    "Plotinus", "Philo", "Saadia", "Gersonides", "Spinoza", "Eckhart", "Buber", "Merton",
]

CREATURES = [
    "Phoenix", "Leviathan", "Simurgh", "Garuda", "Qilin", "Ouroboros", "Griffin",
    "Hydra", "Pegasus", "Kraken", "Basilisk", "Dragon", "Sphinx", "Thunderbird",
    "Fenrir", "Jormungandr", "Roc", "Buraq", "Naga", "Makara", "Kitsune", "Tengu",
    "Kirin", "Anzu", "Manticore", "Chimera", "Sleipnir", "Cerberus", "Behemoth",
    "Ziz", "Huginn", "Muninn", "Apep", "Quetzalcoatl", "Yeti", "Unicorn",
]

OMNIVERSE = [
    "Omniverse", "Hyperverse", "Multiverse", "Xenoverse", "Chronos", "Aether",
    "Zenith", "Nexus", "Singularity", "Continuum", "Paradox", "Horizon", "Vortex",
    "Astral", "Quantum", "Lattice", "Helios", "Nebula", "Pulsar", "Quasar", "Solstice",
    "Equinox", "Eclipse", "Meridian", "Apex", "Nadir", "Genesis", "Epoch", "Cosmos",
    "Infinity", "Vector", "Matrix", "Cipher", "Vectoris", "Monolith", "Prism",
]

QUALIFIERS = [
    "Prime", "Alpha", "Beta", "Gamma", "Delta", "Epsilon", "Zeta", "Theta", "Kappa",
    "Lambda", "Sigma", "Omega", "Core", "Node", "Axis", "Flux", "Wave", "Arc", "Grid",
    "Vault", "Mesh", "Pulse", "Spark", "Drift", "Echo", "Halo", "Nova", "Orb", "Ray",
    "Edge", "Gate", "Seal", "Link", "Sync", "Shard", "Layer", "Frame", "Field", "Ring",
    "Chord", "Phase", "Shift", "Crest", "Spire", "Forge", "Crown", "Beacon", "Anchor",
]

PQC_POOLS = [
    ["FIPS-203-ML-KEM-768", "FIPS-204-ML-DSA-65"],
    ["FIPS-203-ML-KEM-1024", "FIPS-204-ML-DSA-65"],
    ["FIPS-204-ML-DSA-65", "FIPS-205-SLH-DSA"],
    ["FIPS-203-ML-KEM-768", "FIPS-204-ML-DSA-87", "FIPS-205-SLH-DSA"],
]

RULES = ["B3/S23", "B36/S23", "B3/S234", "B3678/S34678"]

CBOM_REFS = {
    "scientist": "urn:cbom:qmoosa:token-runtime",
    "theologian": "urn:cbom:qmoosa:governance-sig",
    "creature": "urn:cbom:qmoosa:automaton-core",
    "omniverse": "urn:cbom:qmoosa:omniverse-bridge",
}

CATEGORY_POOLS = [
    ("scientist", SCIENTISTS),
    ("theologian", THEOLOGIANS),
    ("creature", CREATURES),
    ("omniverse", OMNIVERSE),
]


def load_blockchains() -> List[Dict[str, str]]:
    return json.loads(BLOCKCHAINS_PATH.read_text(encoding="utf-8"))


def make_symbol(base: str, idx: int) -> str:
    clean = "".join(ch for ch in base.upper() if ch.isalnum())[:5]
    suffix = f"{idx:05d}"[-4:]
    return f"Q{clean}{suffix}"[:12]


def pick_chains(idx: int, digest: bytes, chain_ids: List[str]) -> tuple[str, List[str]]:
    """Assign a balanced distinct primaryChain + unique multi-chain companion set."""
    n = len(chain_ids)
    primary_idx = (idx - 1) % n
    primary = chain_ids[primary_idx]
    extra_count = 2 + (digest[3] % 3)  # total 3..5 chains per project
    chosen = [primary]
    step = 1 + (digest[5] % (n - 1))
    cursor = primary_idx
    while len(chosen) < extra_count + 1:
        cursor = (cursor + step) % n
        cand = chain_ids[cursor]
        if cand not in chosen:
            chosen.append(cand)
        else:
            cursor = (cursor + 1) % n
    return primary, chosen


def generate_entries(count: int, chain_ids: List[str]) -> Iterator[Dict[str, object]]:
    for i in range(1, count + 1):
        cat_idx = (i - 1) % 4
        category, pool = CATEGORY_POOLS[cat_idx]
        seq = (i - 1) // 4
        base = pool[seq % len(pool)]
        qual = QUALIFIERS[(seq // len(pool)) % len(QUALIFIERS)]
        cycle = seq // (len(pool) * len(QUALIFIERS))
        display_name = f"{base} {qual}" if cycle == 0 else f"{base} {qual} {cycle + 1}"
        slug = (
            f"{base.lower().replace(' ', '-')}-{qual.lower()}-{i}"
            if i > 4
            else f"{base.lower().replace(' ', '-')}-{qual.lower()}"
        )
        digest = hashlib.sha256(f"{slug}:{i}".encode("utf-8")).digest()
        primary_chain, chains = pick_chains(i, digest, chain_ids)
        epoch_cap = str(500_000 + (digest[0] * 18_000))
        burn_rate_bps = 20 + (digest[1] % 180)
        yield {
            "id": i,
            "slug": slug,
            "name": f"{display_name} Token",
            "symbol": make_symbol(base, i),
            "category": category,
            "lineage": base.replace("-", " "),
            "primaryChain": primary_chain,
            "chains": chains,
            "supplyModel": {
                "type": "unlimited_adaptive",
                "epochCap": epoch_cap,
                "burnRateBps": burn_rate_bps,
            },
            "pqcStandards": PQC_POOLS[digest[2] % len(PQC_POOLS)],
            "automatonRule": RULES[digest[4] % len(RULES)],
            "cbomRef": CBOM_REFS[category],
            "hndlProtected": True,
            "githubOwner": GITHUB_OWNER,
            "projectUrl": f"{PAGES_BASE_URL}/#/project/{slug}",
        }


def render_project_readme(entry: Dict[str, object], chain_map: Dict[str, Dict[str, str]]) -> str:
    p_info = chain_map.get(str(entry["primaryChain"]), {"name": entry["primaryChain"], "ecosystem": "Blockchain", "wallet": "Web3 Wallet", "pqcNote": "PQC migration tracked"})
    chain_lines = "\n".join(
        f"- **{chain_map[c]['name']}** (`{c}`) — {chain_map[c]['ecosystem']} · Wallet: {chain_map[c]['wallet']}"
        for c in entry["chains"]
        if c in chain_map
    )
    supply = entry["supplyModel"]
    return f"""# {entry['name']} (`{entry['symbol']}`)

> Maintained under GitHub profile **[{GITHUB_OWNER}]({GITHUB_PROFILE_URL})** · Monorepo Project ID `#{entry['id']}`

- **Live Page:** {entry['projectUrl']}
- **Category:** `{entry['category']}` ({entry['lineage']})
- **Primary Blockchain:** **{p_info['name']}** (`{entry['primaryChain']}` — {p_info['ecosystem']})
- **PQC Migration Note:** {p_info['pqcNote']}
- **Supply Model:** `{supply['type']}` (Epoch Cap: `{supply['epochCap']}`, Burn Rate: `{supply['burnRateBps']} bps`)
- **Conway Automaton Rule:** `{entry['automatonRule']}`
- **PQC Standards:** {", ".join(entry['pqcStandards'])}
- **Linked CBOM Ref:** `{entry['cbomRef']}`
- **Formal Verification:** `lean-proofs/TokenomicsInvariants.lean` (Lean 4.37.1)

## Target Blockchains ({len(entry['chains'])})

{chain_lines}
"""


def write_jsonl(count: int, out_path: Path, chain_ids: List[str]) -> Counter[str]:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    primary_counts: Counter[str] = Counter()
    with out_path.open("w", encoding="utf-8") as fh:
        for entry in generate_entries(count, chain_ids):
            primary_counts[str(entry["primaryChain"])] += 1
            fh.write(json.dumps(entry, separators=(",", ":")) + "\n")
    return primary_counts


def write_shards(count: int, out_dir: Path, shard_size: int, chain_ids: List[str]) -> tuple[List[str], Counter[str]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    primary_counts: Counter[str] = Counter()
    buffer: List[Dict[str, object]] = []
    shard_files: List[str] = []
    shard_idx = 0

    def flush() -> None:
        nonlocal shard_idx, buffer
        if not buffer:
            return
        name = f"shard-{shard_idx:04d}.json"
        (out_dir / name).write_text(json.dumps(buffer, separators=(",", ":")), encoding="utf-8")
        shard_files.append(name)
        shard_idx += 1
        buffer = []

    for entry in generate_entries(count, chain_ids):
        primary_counts[str(entry["primaryChain"])] += 1
        buffer.append(entry)
        if len(buffer) >= shard_size:
            flush()
    flush()

    manifest = {
        "githubOwner": GITHUB_OWNER,
        "githubProfile": GITHUB_PROFILE_URL,
        "totalEntries": count,
        "distinctPrimaryChains": len(primary_counts),
        "shardSize": shard_size,
        "shardCount": len(shard_files),
        "shards": shard_files,
        "primaryChainDistribution": dict(sorted(primary_counts.items())),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return shard_files, primary_counts


def write_readmes(count: int, out_dir: Path, chain_ids: List[str], chain_map: Dict[str, Dict[str, str]]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for entry in generate_entries(count, chain_ids):
        proj_dir = out_dir / str(entry["slug"])
        proj_dir.mkdir(parents=True, exist_ok=True)
        (proj_dir / "README.md").write_text(render_project_readme(entry, chain_map), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate QMoosa PQC registry entries across 40 blockchains.")
    parser.add_argument("--count", type=int, default=1000, help="Number of entries (e.g. 100000).")
    parser.add_argument("--format", choices=["jsonl", "shards"], default="jsonl")
    parser.add_argument("--shard-size", type=int, default=2500)
    parser.add_argument("--out", required=True, help="Output file (jsonl) or directory (shards).")
    parser.add_argument("--readme-dir", help="Optional directory to write per-project README.md files.")
    parser.add_argument("--readme-limit", type=int, default=24, help="Max per-project READMEs to write.")
    args = parser.parse_args()

    blockchains = load_blockchains()
    chain_ids = [b["id"] for b in blockchains]
    chain_map = {b["id"]: b for b in blockchains}

    out = Path(args.out)
    if args.format == "jsonl":
        dist = write_jsonl(args.count, out, chain_ids)
        print(
            f"Generated {args.count:,} entries across {len(dist)} distinct primary blockchains "
            f"(min={min(dist.values())}, max={max(dist.values())} per chain) -> {out} ({out.stat().st_size:,} bytes)"
        )
    else:
        shards, dist = write_shards(args.count, out, args.shard_size, chain_ids)
        print(
            f"Generated {args.count:,} entries across {len(shards)} shards & "
            f"{len(dist)} distinct primary blockchains -> {out}"
        )

    if args.readme_dir:
        limit = min(args.count, args.readme_limit)
        write_readmes(limit, Path(args.readme_dir), chain_ids, chain_map)
        print(f"Wrote {limit} per-project README.md files -> {args.readme_dir}")


if __name__ == "__main__":
    main()
