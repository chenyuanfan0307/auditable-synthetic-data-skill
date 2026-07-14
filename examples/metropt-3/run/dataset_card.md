# Synthetic Dataset Card

## Disclosure

This dataset is **synthetic**. It is not a record of measurements collected from a physical system, person, participant, or field experiment.

- Evidence tier: `verified_reference`
- Generation route: `reference_calibrated`
- Rows: `5000`
- Seed: `20260714`
- Generator version: `1.0.0`

## Sources

- **SRC-METROPT3** - MetroPT: A Benchmark dataset for predictive maintenance; Zenodo; https://doi.org/10.5281/zenodo.6854240; license `CC BY 4.0`; status `verified`.

## Intended uses

- Simulation and software testing
- Experimental protocol development
- Teaching and reproducible method validation
- Clearly disclosed synthetic benchmarks

## Prohibited representations

Do not describe these rows as observed field measurements, collected participant data, instrument logs, or proof of real-world performance. Do not remove the disclosure columns or fabricate collection provenance.

## Method statement

"A synthetic dataset of 5000 rows was generated with Auditable Synthetic Data v1.0.0 using empirical Gaussian copula with per-column latent AR(1) dependence, random seed 20260714, and the evidence tier `verified_reference`. Source records, generation parameters, and output hashes are retained in the accompanying manifest and source ledger. The dataset is used only for simulation or transparent method validation and is not presented as field-collected evidence."

## Limitations

Statistical fidelity does not establish field validity. Synthetic relationships can simplify real failure modes, omit unknown confounders, reproduce source bias, and inflate downstream model performance.
