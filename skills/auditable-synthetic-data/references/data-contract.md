# Data Contracts

## Specification YAML

Required top-level keys:

- `schema_version`: `"1.0"`
- `dataset`: contains `name` and `mode` (`tabular` or `time_series`); time-series mode also contains `timestamp_column`, `start`, and `frequency_seconds`.
- `columns`: a non-empty list of column definitions.

Numeric column fields:

- `name`, `kind: numeric`, and `distribution` (`normal`, `lognormal`, `uniform`, or `constant`).
- Use `mean` and `std` for normal or lognormal; `min` and `max` for uniform; `value` for constant.
- Optional: `min`, `max`, `integer`, `missing_rate`, `lag1`, and `unit`.

Categorical or Boolean fields:

- `name`, `kind: categorical` or `kind: boolean`, `values`, and `probabilities`.
- Probabilities must be non-negative and sum to one within numerical tolerance.

Optional `correlation` contains `columns` and a square latent-Gaussian `matrix`. Every named column must be numeric.

Reserved output fields are `synthetic_record_id` and `data_origin`; a specification or profile must not define them.

## Reference profile JSON

The `profile` command writes:

- Input filename, SHA-256, row and column counts.
- Mode and optional time-column start/frequency.
- Numeric empirical quantiles, moments, missing rate, latent lag-1 correlation, bounds, and dtype.
- Categorical values and probabilities.
- Regenerated-ID metadata for near-unique identifier columns.
- Latent numeric correlation matrix.
- Source ledger rows and evidence tier.

Profiles contain summaries, not raw rows. Treat them as derived data and preserve source attribution.

## Generation outputs

- `synthetic_data.csv`: generated records with immutable disclosure fields.
- `generation_manifest.json`: generator version, UTC timestamp, mode, seed, row count, algorithm, input hashes, evidence tier, source records, and output SHA-256.
- `dataset_card.md`: disclosure, sources, intended uses, limitations, and a reproducible Methods paragraph.
- `source_ledger.csv`: copied source records, including unverified and blocked leads.

Generation refuses to overwrite an existing output artifact.

## Quality report

Default warning thresholds:

- Two-sample Kolmogorov-Smirnov statistic: `0.15`
- Scaled mean error: `0.10`
- Standard-deviation relative error: `0.15`
- Numeric correlation matrix mean absolute error: `0.10`
- Lag-1 correlation absolute difference: `0.10`
- Missing-rate absolute difference: `0.02`
- Categorical total-variation distance: `0.10`

Use `PASS`, `WARN`, or `N/A` per metric. Constant columns and undefined correlations must be `N/A`, not silently omitted. An overall `PASS` means only that configured diagnostics are within thresholds.
