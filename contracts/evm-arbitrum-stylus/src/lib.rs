//! Arbitrum Stylus (Rust/Wasm) Unlimited-Supply PQC Token Scaffold
//! Enforces Lean 4.37.1 invariants:
//!   - Epoch cap (`requested <= max_emission_per_epoch`)
//!   - Monotonic epoch (`epoch > last_epoch`)
//!   - PQC verification hook (MUST be wired to audited FIPS 204 ML-DSA-65 verifier before production!)
//!
//! Status: SCAFFOLD — NOT audited, NOT wired to a live ML-DSA verifier yet.

pub struct QMoosaStylusState {
    pub total_supply: u128,
    pub total_burned: u128,
    pub max_emission_per_epoch: u128,
    pub last_epoch: u64,
}

impl QMoosaStylusState {
    pub fn mint_with_pqc_gate(
        &mut self,
        epoch: u64,
        requested: u128,
        ml_dsa_verified: bool,
    ) -> Result<u128, &'static str> {
        if !ml_dsa_verified {
            return Err("PQC_SIGNATURE_REQUIRED");
        }
        if epoch <= self.last_epoch {
            return Err("EPOCH_REPLAY_REJECTED");
        }
        if requested > self.max_emission_per_epoch {
            return Err("EPOCH_CAP_EXCEEDED");
        }
        self.total_supply = self
            .total_supply
            .checked_add(requested)
            .ok_or("SUPPLY_OVERFLOW")?;
        self.last_epoch = epoch;
        Ok(self.total_supply)
    }

    pub fn burn(&mut self, amount: u128) -> Result<u128, &'static str> {
        if amount > self.total_supply {
            return Err("INSUFFICIENT_SUPPLY_TO_BURN");
        }
        self.total_supply -= amount;
        self.total_burned = self
            .total_burned
            .checked_add(amount)
            .ok_or("BURN_COUNTER_OVERFLOW")?;
        Ok(self.total_supply)
    }
}
