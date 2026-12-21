//! QMoosa Conway Automaton State & Tokenomics Invariant Mirror (Rust Scaffold)
//! Mirrors `lean-proofs/TokenomicsInvariants.lean` and `conway_engine.py`.
//! Status: SCAFFOLD — compile with `cargo test` once Rust/Cargo is installed.

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TokenState {
    pub total_supply: u128,
    pub total_burned: u128,
    pub max_emission_per_epoch: u128,
    pub last_epoch: u64,
    pub pqc_verified: bool,
}

impl TokenState {
    /// Theorem 1, 3, 4 mirror: strict cap, monotonic epoch, PQC gate.
    pub fn mint(&mut self, epoch: u64, requested: u128) -> bool {
        if !self.pqc_verified || epoch <= self.last_epoch || requested > self.max_emission_per_epoch {
            return false;
        }
        match self.total_supply.checked_add(requested) {
            Some(next) => {
                self.total_supply = next;
                self.last_epoch = epoch;
                true
            }
            None => false,
        }
    }

    /// Theorem 2 mirror: overflow/underflow-safe burn conservation.
    pub fn burn(&mut self, amount: u128) -> bool {
        if amount > self.total_supply {
            return false;
        }
        match self.total_burned.checked_add(amount) {
            Some(next_burned) => {
                self.total_supply -= amount;
                self.total_burned = next_burned;
                true
            }
            None => false,
        }
    }
}
