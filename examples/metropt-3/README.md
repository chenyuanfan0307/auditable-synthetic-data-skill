# MetroPT-3 reference-calibrated example

This example uses the openly licensed record [MetroPT: A Benchmark dataset for predictive maintenance](https://doi.org/10.5281/zenodo.6854240) (CC BY 4.0).

The raw `dataset_train.csv` file is deliberately not committed. The checked-in demonstration profile is derived from a complete-line 52,428,669-byte prefix sample, SHA-256 `8efde62d2dfc9829344129551e8a1ae818af512073650c8a88b83d488e2a8d5a`. It demonstrates the workflow but is not statistically representative of the full 1.65 GB dataset.

Download the authoritative file or reproduce the documented prefix sample under `work/raw/metropt-3/`, verify its hash, and then run:

```bash
python skills/auditable-synthetic-data/scripts/synthetic_data.py profile \
  --input work/raw/metropt-3/dataset_train-prefix.csv \
  --time-column timestamp \
  --source-ledger examples/metropt-3/source_ledger.csv \
  --output examples/metropt-3/reference_profile.json

python skills/auditable-synthetic-data/scripts/synthetic_data.py generate \
  --profile examples/metropt-3/reference_profile.json \
  --rows 5000 --seed 20260714 \
  --output-dir examples/metropt-3/run

python skills/auditable-synthetic-data/scripts/synthetic_data.py validate \
  --reference work/raw/metropt-3/dataset_train-prefix.csv \
  --synthetic examples/metropt-3/run/synthetic_data.csv \
  --time-column timestamp \
  --output-dir examples/metropt-3/run
```

Every committed generated row retains `data_origin=synthetic`. Statistical fidelity does not establish field validity.

## Checked-in demonstration

- Profile input: 328,718 complete rows and 21 columns from the documented prefix sample
- Generated output: 5,000 rows with seed `20260714`
- Evidence tier: `verified_reference`
- Diagnostic result: `PASS` under the default thresholds

The generated files are under [`run/`](run/). This PASS describes only the configured statistical checks against the prefix sample.
