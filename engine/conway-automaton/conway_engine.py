#!/usr/bin/env python3
"""
QMoosa Conway Automaton Adaptive Emission Engine.

Mirrors the invariants proven in lean-proofs/TokenomicsInvariants.lean:
  1. Epoch monotonicity (epoch > last_epoch)
  2. Strict per-epoch emission cap (minted <= max_emission_per_epoch)
  3. Safe burn conservation (burn_amount <= total_supply)
  4. PQC verification gate (must be verified before minting)

Supports standard Life (B3/S23), HighLife (B36/S23), and arbitrary B/S rules.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import FrozenSet, Tuple


def parse_rule(rule: str) -> Tuple[FrozenSet[int], FrozenSet[int]]:
    """Parse Life-like rule string such as 'B3/S23' or 'B36/S23'."""
    parts = rule.upper().split("/")
    if len(parts) != 2 or not parts[0].startswith("B") or not parts[1].startswith("S"):
        raise ValueError(f"Invalid cellular automaton rule: {rule!r}")
    birth = frozenset(int(ch) for ch in parts[0][1:])
    survive = frozenset(int(ch) for ch in parts[1][1:])
    return birth, survive


@dataclass(frozen=True)
class EpochSnapshot:
    epoch: int
    live_cells: int
    density: float
    entropy_hex: str
    emission: int


@dataclass
class TokenState:
    total_supply: int = 0
    total_burned: int = 0
    max_emission_per_epoch: int = 1_000_000
    last_epoch: int = 0
    pqc_verified: bool = False

    def mint(self, epoch: int, requested: int) -> bool:
        if not (self.pqc_verified and epoch > self.last_epoch and 0 <= requested <= self.max_emission_per_epoch):
            return False
        self.total_supply += requested
        self.last_epoch = epoch
        return True

    def burn(self, amount: int) -> bool:
        if amount < 0 or amount > self.total_supply:
            return False
        self.total_supply -= amount
        self.total_burned += amount
        return True


class ConwayAutomatonEngine:
    def __init__(self, width: int = 24, height: int = 24, rule: str = "B3/S23") -> None:
        self.width = width
        self.height = height
        self.rule = rule
        self.birth, self.survive = parse_rule(rule)
        self.grid = [[0 for _ in range(width)] for _ in range(height)]
        self.epoch = 0

    def seed_glider(self, ox: int = 2, oy: int = 2) -> None:
        coords = [(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)]
        for dx, dy in coords:
            self.grid[(oy + dy) % self.height][(ox + dx) % self.width] = 1

    def live_cells(self) -> int:
        return sum(sum(row) for row in self.grid)

    def entropy_hex(self) -> str:
        bits = "".join(str(cell) for row in self.grid for cell in row)
        payload = f"{self.rule}:{self.epoch}:{bits}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def step(self, max_emission_per_epoch: int) -> EpochSnapshot:
        next_grid = [[0 for _ in range(self.width)] for _ in range(self.height)]
        for y in range(self.height):
            for x in range(self.width):
                neighbors = 0
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dx == 0 and dy == 0:
                            continue
                        neighbors += self.grid[(y + dy) % self.height][(x + dx) % self.width]
                alive = self.grid[y][x] == 1
                if alive and neighbors in self.survive:
                    next_grid[y][x] = 1
                elif not alive and neighbors in self.birth:
                    next_grid[y][x] = 1

        self.grid = next_grid
        self.epoch += 1
        live = self.live_cells()
        density = live / float(self.width * self.height)
        digest = self.entropy_hex()
        # Deterministic adaptive emission bounded strictly by [0, max_emission_per_epoch]
        entropy_factor = int(digest[:4], 16) / 65535.0
        raw_emission = int(max_emission_per_epoch * min(1.0, density * 4.0) * (0.25 + 0.75 * entropy_factor))
        emission = min(raw_emission, max_emission_per_epoch)
        return EpochSnapshot(
            epoch=self.epoch,
            live_cells=live,
            density=round(density, 4),
            entropy_hex=digest,
            emission=emission,
        )


def self_test() -> None:
    engine = ConwayAutomatonEngine(width=16, height=16, rule="B3/S23")
    engine.seed_glider(2, 2)
    engine.seed_glider(9, 8)
    state = TokenState(max_emission_per_epoch=1_000_000, pqc_verified=True)

    # Unverified token cannot mint (matches Lean Theorem 4)
    unverified = TokenState(max_emission_per_epoch=1_000_000, pqc_verified=False)
    assert not unverified.mint(1, 100), "Unverified state must not mint"

    for _ in range(5):
        snap = engine.step(state.max_emission_per_epoch)
        before = state.total_supply
        assert state.mint(snap.epoch, snap.emission), "Valid epoch mint failed"
        assert state.total_supply <= before + state.max_emission_per_epoch, "Cap invariant violated"
        assert not state.mint(snap.epoch, 1), "Replay mint in same epoch must fail"
        print(
            f"epoch={snap.epoch} live={snap.live_cells} density={snap.density:.4f} "
            f"emission={snap.emission:,} supply={state.total_supply:,} sha256={snap.entropy_hex[:12]}..."
        )

    # Burn conservation check (matches Lean Theorem 2)
    total_before = state.total_supply + state.total_burned
    assert state.burn(10_000)
    assert state.total_supply + state.total_burned == total_before, "Burn conservation violated"
    assert not state.burn(state.total_supply + 1), "Over-burn must fail"
    print(f"PASS: Conway self-test ok (supply={state.total_supply:,}, burned={state.total_burned:,})")


if __name__ == "__main__":
    self_test()
