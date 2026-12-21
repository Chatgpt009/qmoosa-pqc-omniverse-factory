// Solana Anchor / SPL Token-2022 Unlimited Adaptive Mint Scaffold
// Status: SCAFFOLD — requires Anchor CLI, Cargo, SPL Token-2022 CPI, and audited FIPS 204 ML-DSA-65 verification.

pub struct QMoosaSolanaState {
    pub total_supply: u64,
    pub total_burned: u64,
    pub max_emission_per_epoch: u64,
    pub last_epoch: u64,
}

impl QMoosaSolanaState {
    pub fn validate_epoch_mint(
        &mut self,
        epoch: u64,
        requested: u64,
        pqc_verified: bool,
    ) -> Result<(), &'static str> {
        if !pqc_verified {
            return Err("PqcVerificationMissing");
        }
        if epoch <= self.last_epoch {
            return Err("NonMonotonicEpoch");
        }
        if requested > self.max_emission_per_epoch {
            return Err("EpochCapExceeded");
        }
        self.total_supply = self
            .total_supply
            .checked_add(requested)
            .ok_or("SupplyOverflow")?;
        self.last_epoch = epoch;
        Ok(())
    }
}
