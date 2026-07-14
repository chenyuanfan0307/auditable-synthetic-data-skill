---
name: auditable-synthetic-data
description: Search for and verify authoritative standards, public engineering cases, and licensed reference datasets; profile CSV data; generate reproducible, explicitly labeled synthetic tabular or sensor time-series data; and produce provenance ledgers, manifests, dataset cards, and statistical quality reports. Use for simulation, software testing, experiment design, teaching, or transparent method validation when synthetic data must not be misrepresented as real measurements.
---

# Auditable Synthetic Data

## Workflow

1. Define the intended simulation or validation task, variables, units, sampling interval, row count, and hard engineering constraints.
2. Search authoritative sources before generating data:
   - Prefer standards bodies, regulators, government portals, and first-party dataset repositories.
   - Verify title, organization, version/date, stable URL or DOI, license, and what each source actually supports.
   - Read `references/source-verification.md` before recording or using sources.
3. Create `source_ledger.csv` from `assets/source_ledger_template.csv`. Keep unverified or blocked leads in the ledger, but do not use them as verified calibration evidence.
4. Select one generation route:
   - **Reference-calibrated:** Profile an authorized CSV, then generate from its empirical marginals, latent correlations, and optional lag-1 time dependence.
   - **Specification-driven:** Copy `assets/spec_template.yaml`, state every distribution and constraint explicitly, and generate without claiming a real-data calibration.
5. Generate into a new output directory. Preserve the forced `data_origin=synthetic` column, manifest, dataset card, and source ledger.
6. Validate the generated data against the reference CSV or specification. Treat fidelity metrics as diagnostics, not proof of field validity.
7. Report the evidence tier and limitations wherever the data or results are used.

## Integrity Rules

- Refuse requests to hide synthetic origin, forge collection records, invent instruments or participants, fabricate ethics approval, remove disclosure fields, or evade reviewers or detection systems.
- Do not present synthetic or schema-derived results as field performance. Use them only for simulation, protocol validation, software testing, teaching, or clearly disclosed synthetic experiments.
- Do not invent standard clauses, dataset licenses, authors, DOIs, or source metadata. Leave unknown fields blank and mark the source `unverified` or `blocked`.
- Do not redistribute raw reference data unless its license permits redistribution. Keep raw downloads outside the deliverable or in an ignored `work/raw/` directory.
- Do not use labels, direct alarms, target outcomes, or future information as generation inputs when they would leak into a downstream evaluation. Separate data generation from model evaluation and split real events by event or group.
- Provide a transparent Methods statement from the generated dataset card when helping with a report or manuscript.

## CLI

Set `SCRIPT` to this skill's `scripts/synthetic_data.py`.

Profile an authorized reference CSV:

```bash
python "$SCRIPT" profile --input reference.csv --time-column timestamp --source-ledger source_ledger.csv --output reference_profile.json
```

Generate from a profile or a YAML specification:

```bash
python "$SCRIPT" generate --profile reference_profile.json --rows 5000 --seed 20260714 --output-dir run
python "$SCRIPT" generate --spec spec.yaml --source-ledger source_ledger.csv --rows 5000 --seed 20260714 --output-dir run
```

Validate against the source or specification:

```bash
python "$SCRIPT" validate --reference reference.csv --synthetic run/synthetic_data.csv --time-column timestamp --output-dir run
python "$SCRIPT" validate --spec spec.yaml --synthetic run/synthetic_data.csv --output-dir run
```

Read `references/data-contract.md` before changing the specification, profile, manifest, or quality-report schemas.

## Required Handoff

Return these artifacts together:

- `synthetic_data.csv`
- `generation_manifest.json`
- `dataset_card.md`
- `quality_report.md` and `quality_report.json` after validation
- `source_ledger.csv`

State the seed, evidence tier, source status, warnings, and the sentence: “Statistical fidelity does not establish field validity.”
