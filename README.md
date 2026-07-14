<p align="center">
  <img src="docs/assets/hero.svg" alt="Auditable Synthetic Data" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/chenyuanfan0307/auditable-synthetic-data-skill/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/chenyuanfan0307/auditable-synthetic-data-skill/ci.yml?branch=main&style=flat-square&label=tests&color=0f766e" /></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-1d4ed8?style=flat-square" />
  <img alt="Codex Skill" src="https://img.shields.io/badge/Codex-Skill-0b1628?style=flat-square" />
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-0f766e?style=flat-square" /></a>
</p>

<p align="center"><strong>Evidence-grounded, reproducible, and explicitly synthetic.</strong></p>
<p align="center"><a href="README.zh-CN.md">简体中文</a></p>

Auditable Synthetic Data is a Codex skill and deterministic Python CLI for finding verifiable engineering evidence, profiling authorized CSV references, generating synthetic tabular or sensor time-series data, and packaging every run with provenance and quality diagnostics.

> [!IMPORTANT]
> This project does not hide synthetic origin or fabricate experiments. Every output carries `data_origin=synthetic`, a generation manifest, a dataset card, and the statement: **Statistical fidelity does not establish field validity.**

## What it produces

- A source ledger with verification and license status
- Reference-calibrated empirical Gaussian-copula data
- Specification-driven engineering sensor data
- Seeded and reproducible CSV output
- A manifest, dataset card, and statistical quality report
- Explicit evidence tiers that cannot be upgraded by impressive model metrics

```mermaid
flowchart LR
  A[Authoritative sources] --> B[Source ledger]
  C[Authorized CSV or YAML spec] --> D[Profile and constraints]
  B --> E[Seeded generator]
  D --> E
  E --> F[Synthetic CSV]
  E --> G[Manifest and dataset card]
  F --> H[Quality report]
```

## Quick start

```powershell
git clone https://github.com/chenyuanfan0307/auditable-synthetic-data-skill.git
cd auditable-synthetic-data-skill
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\scripts\install-codex-skill.ps1
```

Restart Codex after installation, then invoke `$auditable-synthetic-data`.

## Three commands

```powershell
$python = '.\.venv\Scripts\python.exe'
$cli = 'skills\auditable-synthetic-data\scripts\synthetic_data.py'

# 1. Profile an authorized reference CSV
& $python $cli profile --input reference.csv --time-column timestamp `
  --source-ledger source_ledger.csv --output reference_profile.json

# 2. Generate 5,000 disclosed synthetic rows
& $python $cli generate --profile reference_profile.json --rows 5000 `
  --seed 20260714 --output-dir run

# 3. Validate fidelity and constraints
& $python $cli validate --reference reference.csv --synthetic run\synthetic_data.csv `
  --time-column timestamp --output-dir run
```

For a self-contained specification-driven run, start with [`spec_template.yaml`](skills/auditable-synthetic-data/assets/spec_template.yaml). See the [MetroPT-3 example](examples/metropt-3/) for a licensed real-data reference workflow.

## Output contract

| Artifact | Purpose |
|---|---|
| `synthetic_data.csv` | Synthetic rows with immutable disclosure fields |
| `generation_manifest.json` | Seed, algorithm, hashes, sources, and evidence tier |
| `dataset_card.md` | Intended uses, limitations, and a transparent Methods statement |
| `quality_report.md/json` | Marginal, correlation, lag, missingness, and constraint diagnostics |
| `source_ledger.csv` | Verified, unverified, and blocked source records |

Default warning thresholds are documented in the [data contract](skills/auditable-synthetic-data/references/data-contract.md). A diagnostic PASS is not a claim of real-world validity.

## Development

```powershell
& .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
& .\.venv\Scripts\python.exe -m pytest
```

## License

Code is available under the [MIT License](LICENSE). Reference datasets retain their original licenses and attribution requirements.
