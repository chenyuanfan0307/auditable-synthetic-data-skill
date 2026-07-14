#!/usr/bin/env python3
"""Profile, generate, and validate explicitly labeled synthetic datasets."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import yaml
from scipy.stats import ks_2samp, norm


VERSION = "1.0.0"
SCHEMA_VERSION = "1.0"
RESERVED_COLUMNS = {"synthetic_record_id", "data_origin"}
LEDGER_COLUMNS = [
    "source_id",
    "source_type",
    "title",
    "organization",
    "url_or_doi",
    "version_or_date",
    "license",
    "access_date",
    "variables_supported",
    "constraints_supported",
    "verification_status",
    "notes",
]
SOURCE_TYPES = {"standard", "dataset", "case", "paper"}
SOURCE_STATUSES = {"verified", "unverified", "blocked"}
THRESHOLDS = {
    "ks": 0.15,
    "mean_error": 0.10,
    "std_error": 0.15,
    "correlation_mae": 0.10,
    "lag1_error": 0.10,
    "missing_rate_error": 0.02,
    "categorical_tvd": 0.10,
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, payload: dict[str, Any]) -> None:
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite existing artifact: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_yaml(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"YAML root must be a mapping: {path}")
    return payload


def json_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    return value


def read_source_ledger(path: Path | None) -> list[dict[str, str]]:
    if path is None:
        return []
    table = pd.read_csv(path, dtype=str, keep_default_na=False)
    missing = [column for column in LEDGER_COLUMNS if column not in table.columns]
    if missing:
        raise ValueError(f"Source ledger is missing columns: {', '.join(missing)}")
    records: list[dict[str, str]] = []
    for row_number, row in table[LEDGER_COLUMNS].iterrows():
        record = {column: str(row[column]).strip() for column in LEDGER_COLUMNS}
        source_type = record["source_type"].lower()
        status = record["verification_status"].lower()
        if source_type not in SOURCE_TYPES:
            raise ValueError(f"Ledger row {row_number + 2} has invalid source_type: {source_type}")
        if status not in SOURCE_STATUSES:
            raise ValueError(f"Ledger row {row_number + 2} has invalid verification_status: {status}")
        record["source_type"] = source_type
        record["verification_status"] = status
        if status == "verified":
            required = ["source_id", "title", "organization", "url_or_doi", "license", "access_date"]
            blank = [field for field in required if not record[field]]
            if blank:
                raise ValueError(
                    f"Ledger row {row_number + 2} cannot be verified with blank fields: {', '.join(blank)}"
                )
        records.append(record)
    return records


def write_source_ledger(path: Path, records: list[dict[str, str]]) -> None:
    if path.exists():
        raise FileExistsError(f"Refusing to overwrite existing artifact: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(records, columns=LEDGER_COLUMNS).to_csv(path, index=False, encoding="utf-8")


def evidence_tier(records: list[dict[str, str]], route: str) -> str:
    verified_types = {
        record["source_type"]
        for record in records
        if record["verification_status"] == "verified" and record["license"]
    }
    if route == "reference_calibrated":
        return "verified_reference" if "dataset" in verified_types else "unverified_reference"
    return "evidence_informed_specification" if verified_types & {"standard", "dataset"} else "user_specified"


def latent_scores(series: pd.Series) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    ranks = numeric.rank(method="average", pct=True)
    clipped = ranks.clip(1e-6, 1 - 1e-6)
    return pd.Series(norm.ppf(clipped), index=series.index, dtype=float)


def lag1(series: pd.Series) -> float | None:
    latent = latent_scores(series)
    paired = pd.concat([latent.shift(1), latent], axis=1).dropna()
    if len(paired) < 3 or paired.iloc[:, 0].std() == 0 or paired.iloc[:, 1].std() == 0:
        return None
    value = paired.iloc[:, 0].corr(paired.iloc[:, 1])
    return None if pd.isna(value) else float(np.clip(value, -0.99, 0.99))


def infer_kind(series: pd.Series, name: str, row_count: int) -> str:
    non_null = series.dropna()
    if non_null.empty:
        return "categorical"
    unique_count = int(non_null.nunique(dropna=True))
    unique_ratio = unique_count / max(len(non_null), 1)
    lowered = name.lower()
    if lowered == "id" or lowered.endswith("_id") or lowered.endswith("id"):
        return "id"
    if pd.api.types.is_bool_dtype(non_null):
        return "boolean"
    if pd.api.types.is_numeric_dtype(non_null):
        values = set(pd.to_numeric(non_null, errors="coerce").dropna().unique().tolist())
        if values and values.issubset({0, 1}) and unique_count <= 2:
            return "boolean"
        return "numeric"
    if unique_ratio >= 0.98:
        return "id"
    if unique_count <= min(100, max(20, int(row_count * 0.10))):
        return "categorical"
    return "id"


def categorical_profile(series: pd.Series, kind: str) -> dict[str, Any]:
    non_null = series.dropna()
    counts = non_null.value_counts(normalize=True, dropna=True)
    return {
        "kind": kind,
        "dtype": str(series.dtype),
        "missing_rate": float(series.isna().mean()),
        "values": [json_value(value) for value in counts.index.tolist()],
        "probabilities": [float(value) for value in counts.values.tolist()],
    }


def numeric_profile(series: pd.Series) -> dict[str, Any]:
    numeric = pd.to_numeric(series, errors="coerce")
    non_null = numeric.dropna()
    if non_null.empty:
        raise ValueError(f"Numeric column contains no usable values: {series.name}")
    probabilities = np.linspace(0.0, 1.0, 1001)
    quantiles = np.quantile(non_null.to_numpy(dtype=float), probabilities)
    std = float(non_null.std(ddof=1)) if len(non_null) > 1 else 0.0
    return {
        "kind": "numeric",
        "dtype": str(series.dtype),
        "integer": bool(pd.api.types.is_integer_dtype(series.dtype)),
        "missing_rate": float(numeric.isna().mean()),
        "min": float(non_null.min()),
        "max": float(non_null.max()),
        "mean": float(non_null.mean()),
        "std": std,
        "constant": bool(std == 0.0),
        "quantile_probabilities": [float(value) for value in probabilities],
        "quantile_values": [float(value) for value in quantiles],
        "lag1": lag1(numeric),
    }


def profile_csv(
    input_path: Path,
    output_path: Path,
    time_column: str | None = None,
    source_ledger: Path | None = None,
) -> dict[str, Any]:
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing artifact: {output_path}")
    frame = pd.read_csv(input_path)
    collision = RESERVED_COLUMNS & set(frame.columns)
    if collision:
        raise ValueError(
            "Reference CSV contains reserved synthetic disclosure columns: " + ", ".join(sorted(collision))
        )
    if frame.empty:
        raise ValueError("Reference CSV is empty")

    time_info: dict[str, Any] | None = None
    if time_column:
        if time_column not in frame.columns:
            raise ValueError(f"Time column not found: {time_column}")
        parsed = pd.to_datetime(frame[time_column], errors="coerce", utc=True)
        if parsed.isna().any():
            raise ValueError(f"Time column contains unparseable values: {time_column}")
        order = np.argsort(parsed.to_numpy())
        frame = frame.iloc[order].reset_index(drop=True)
        parsed = parsed.iloc[order].reset_index(drop=True)
        intervals = parsed.diff().dt.total_seconds().dropna()
        frequency = float(intervals.median()) if not intervals.empty else 1.0
        if frequency <= 0:
            raise ValueError("Time column must increase with a positive median interval")
        time_info = {
            "column": time_column,
            "start": parsed.iloc[0].isoformat(),
            "frequency_seconds": frequency,
        }

    columns: dict[str, Any] = {}
    numeric_names: list[str] = []
    for name in frame.columns:
        if name == time_column:
            columns[name] = {"kind": "datetime", "dtype": str(frame[name].dtype), "missing_rate": 0.0}
            continue
        kind = infer_kind(frame[name], name, len(frame))
        if kind == "numeric":
            columns[name] = numeric_profile(frame[name])
            if not columns[name]["constant"]:
                numeric_names.append(name)
        elif kind in {"categorical", "boolean"}:
            columns[name] = categorical_profile(frame[name], kind)
        else:
            columns[name] = {
                "kind": "id",
                "dtype": str(frame[name].dtype),
                "missing_rate": float(frame[name].isna().mean()),
                "generation": "regenerate",
            }

    if numeric_names:
        latent = pd.DataFrame({name: latent_scores(frame[name]) for name in numeric_names})
        correlation = latent.corr().fillna(0.0)
        correlation_values = correlation.to_numpy(dtype=float, copy=True)
        np.fill_diagonal(correlation_values, 1.0)
        correlation_payload = {
            "columns": numeric_names,
            "matrix": correlation_values.tolist(),
        }
    else:
        correlation_payload = {"columns": [], "matrix": []}

    sources = read_source_ledger(source_ledger)
    payload = {
        "schema_version": SCHEMA_VERSION,
        "created_at": utc_now(),
        "mode": "time_series" if time_info else "tabular",
        "input": {
            "filename": input_path.name,
            "sha256": sha256_file(input_path),
            "rows": int(len(frame)),
            "columns": int(len(frame.columns)),
        },
        "time": time_info,
        "column_order": frame.columns.tolist(),
        "columns": columns,
        "correlation": correlation_payload,
        "sources": sources,
        "evidence_tier": evidence_tier(sources, "reference_calibrated"),
    }
    write_json(output_path, payload)
    return payload


def validate_spec(spec: dict[str, Any]) -> dict[str, Any]:
    if str(spec.get("schema_version")) != SCHEMA_VERSION:
        raise ValueError(f"Specification schema_version must be {SCHEMA_VERSION}")
    dataset = spec.get("dataset")
    columns = spec.get("columns")
    if not isinstance(dataset, dict) or not dataset.get("name"):
        raise ValueError("Specification dataset.name is required")
    mode = dataset.get("mode")
    if mode not in {"tabular", "time_series"}:
        raise ValueError("Specification dataset.mode must be tabular or time_series")
    if mode == "time_series":
        required = ["timestamp_column", "start", "frequency_seconds"]
        blank = [field for field in required if dataset.get(field) in {None, ""}]
        if blank:
            raise ValueError("Time-series specification is missing: " + ", ".join(blank))
        pd.Timestamp(dataset["start"])
        if float(dataset["frequency_seconds"]) <= 0:
            raise ValueError("frequency_seconds must be positive")
    if not isinstance(columns, list) or not columns:
        raise ValueError("Specification columns must be a non-empty list")

    names: list[str] = []
    numeric_names: set[str] = set()
    for column in columns:
        if not isinstance(column, dict) or not column.get("name"):
            raise ValueError("Every column requires a name")
        name = str(column["name"])
        if name in names:
            raise ValueError(f"Duplicate specification column: {name}")
        if name in RESERVED_COLUMNS:
            raise ValueError(f"Specification uses reserved disclosure column: {name}")
        names.append(name)
        kind = column.get("kind")
        missing_rate = float(column.get("missing_rate", 0.0))
        if not 0.0 <= missing_rate <= 1.0:
            raise ValueError(f"missing_rate must be between 0 and 1 for {name}")
        if kind == "numeric":
            numeric_names.add(name)
            distribution = column.get("distribution")
            if distribution not in {"normal", "lognormal", "uniform", "constant"}:
                raise ValueError(f"Unsupported numeric distribution for {name}: {distribution}")
            if distribution in {"normal", "lognormal"}:
                if "mean" not in column or "std" not in column or float(column["std"]) < 0:
                    raise ValueError(f"{distribution} column {name} requires mean and non-negative std")
                if distribution == "lognormal" and float(column["mean"]) <= 0:
                    raise ValueError(f"Lognormal mean must be positive for {name}")
            elif distribution == "uniform":
                if "min" not in column or "max" not in column or float(column["min"]) >= float(column["max"]):
                    raise ValueError(f"Uniform column {name} requires min < max")
            elif "value" not in column:
                raise ValueError(f"Constant column {name} requires value")
            if "min" in column and "max" in column and float(column["min"]) > float(column["max"]):
                raise ValueError(f"Column {name} has min > max")
            phi = float(column.get("lag1", 0.0))
            if not -0.99 <= phi <= 0.99:
                raise ValueError(f"lag1 must be between -0.99 and 0.99 for {name}")
        elif kind in {"categorical", "boolean"}:
            values = column.get("values")
            probabilities = column.get("probabilities")
            if not isinstance(values, list) or not isinstance(probabilities, list) or len(values) != len(probabilities):
                raise ValueError(f"Column {name} requires equally sized values and probabilities")
            probs = np.asarray(probabilities, dtype=float)
            if len(probs) == 0 or np.any(probs < 0) or not np.isclose(probs.sum(), 1.0):
                raise ValueError(f"Probabilities must be non-negative and sum to one for {name}")
        else:
            raise ValueError(f"Unsupported kind for {name}: {kind}")

    correlation = spec.get("correlation")
    if correlation is not None:
        corr_columns = correlation.get("columns")
        matrix = np.asarray(correlation.get("matrix"), dtype=float)
        if not isinstance(corr_columns, list) or matrix.shape != (len(corr_columns), len(corr_columns)):
            raise ValueError("Correlation matrix shape must match correlation.columns")
        if len(set(corr_columns)) != len(corr_columns) or not set(corr_columns).issubset(numeric_names):
            raise ValueError("Correlation columns must be unique numeric specification columns")
        if not np.allclose(matrix, matrix.T) or not np.allclose(np.diag(matrix), 1.0):
            raise ValueError("Correlation matrix must be symmetric with a unit diagonal")
        if np.linalg.eigvalsh(matrix).min() < -1e-8:
            raise ValueError("Correlation matrix must be positive semidefinite")
    return spec


def nearest_correlation(matrix: np.ndarray) -> np.ndarray:
    if matrix.size == 0:
        return matrix
    symmetric = (matrix + matrix.T) / 2.0
    values, vectors = np.linalg.eigh(symmetric)
    clipped = vectors @ np.diag(np.clip(values, 1e-8, None)) @ vectors.T
    scale = np.sqrt(np.diag(clipped))
    normalized = clipped / np.outer(scale, scale)
    np.fill_diagonal(normalized, 1.0)
    return normalized


def simulate_latent(rows: int, correlation: np.ndarray, phis: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    width = len(phis)
    if width == 0:
        return np.empty((rows, 0))
    correlation = nearest_correlation(correlation)
    scales = np.sqrt(np.maximum(1.0 - np.square(phis), 1e-8))
    persistence = np.outer(phis, phis)
    innovation_scale = np.outer(scales, scales)
    innovation_correlation = correlation * (1.0 - persistence) / innovation_scale
    np.fill_diagonal(innovation_correlation, 1.0)
    innovation_correlation = nearest_correlation(innovation_correlation)
    innovations = rng.multivariate_normal(np.zeros(width), innovation_correlation, size=rows)
    latent = np.empty_like(innovations)
    latent[0] = innovations[0]
    for index in range(1, rows):
        latent[index] = phis * latent[index - 1] + scales * innovations[index]
    return latent


def correlation_for_columns(
    numeric_names: list[str], correlation_payload: dict[str, Any] | None
) -> np.ndarray:
    matrix = np.eye(len(numeric_names), dtype=float)
    if not correlation_payload:
        return matrix
    source_names = list(correlation_payload.get("columns", []))
    source_matrix = np.asarray(correlation_payload.get("matrix", []), dtype=float)
    if source_matrix.shape != (len(source_names), len(source_names)):
        raise ValueError("Stored correlation matrix shape is invalid")
    positions = {name: index for index, name in enumerate(numeric_names)}
    for left_index, left_name in enumerate(source_names):
        if left_name not in positions:
            continue
        for right_index, right_name in enumerate(source_names):
            if right_name in positions:
                matrix[positions[left_name], positions[right_name]] = source_matrix[left_index, right_index]
    return nearest_correlation(matrix)


def apply_missingness(values: np.ndarray, rate: float, rng: np.random.Generator) -> np.ndarray:
    if rate <= 0:
        return values
    result = values.astype(object if values.dtype.kind not in "fc" else float, copy=True)
    result[rng.random(len(result)) < rate] = np.nan
    return result


def stratified_probabilities(values: np.ndarray) -> np.ndarray:
    """Map latent ranks to evenly spaced probabilities without changing rank order."""
    order = np.argsort(values, kind="mergesort")
    probabilities = np.empty(len(values), dtype=float)
    probabilities[order] = (np.arange(len(values), dtype=float) + 0.5) / len(values)
    return probabilities


def profile_frame(profile: dict[str, Any], rows: int, rng: np.random.Generator) -> pd.DataFrame:
    definitions = profile["columns"]
    numeric_names = [name for name, item in definitions.items() if item["kind"] == "numeric"]
    phis = np.asarray([float(definitions[name].get("lag1") or 0.0) for name in numeric_names], dtype=float)
    correlation = correlation_for_columns(numeric_names, profile.get("correlation"))
    latent = simulate_latent(rows, correlation, phis, rng)
    generated: dict[str, Any] = {}

    for index, name in enumerate(numeric_names):
        item = definitions[name]
        if item.get("constant"):
            values = np.full(rows, float(item["mean"]))
        else:
            probabilities = np.asarray(item["quantile_probabilities"], dtype=float)
            quantiles = np.asarray(item["quantile_values"], dtype=float)
            values = np.interp(stratified_probabilities(latent[:, index]), probabilities, quantiles)
        values = np.clip(values, float(item["min"]), float(item["max"]))
        if item.get("integer"):
            values = np.rint(values)
        generated[name] = apply_missingness(values, float(item.get("missing_rate", 0.0)), rng)

    for name, item in definitions.items():
        kind = item["kind"]
        if kind in {"categorical", "boolean"}:
            values = np.asarray(item["values"], dtype=object)
            probabilities = np.asarray(item["probabilities"], dtype=float)
            sampled = rng.choice(values, size=rows, p=probabilities)
            generated[name] = apply_missingness(sampled, float(item.get("missing_rate", 0.0)), rng)
        elif kind == "id":
            generated[name] = np.asarray([f"{name}-SYN-{index + 1:06d}" for index in range(rows)])

    if profile.get("time"):
        time_info = profile["time"]
        start = pd.Timestamp(time_info["start"])
        delta = pd.to_timedelta(float(time_info["frequency_seconds"]), unit="s")
        generated[time_info["column"]] = pd.date_range(start=start, periods=rows, freq=delta)

    frame = pd.DataFrame(generated)
    ordered = [name for name in profile["column_order"] if name in frame.columns]
    return frame[ordered]


def spec_frame(spec: dict[str, Any], rows: int, rng: np.random.Generator) -> pd.DataFrame:
    definitions = spec["columns"]
    numeric = [item for item in definitions if item["kind"] == "numeric"]
    numeric_names = [str(item["name"]) for item in numeric]
    phis = np.asarray([float(item.get("lag1", 0.0)) for item in numeric], dtype=float)
    correlation = correlation_for_columns(numeric_names, spec.get("correlation"))
    latent = simulate_latent(rows, correlation, phis, rng)
    generated: dict[str, Any] = {}

    dataset = spec["dataset"]
    if dataset["mode"] == "time_series":
        start = pd.Timestamp(dataset["start"])
        delta = pd.to_timedelta(float(dataset["frequency_seconds"]), unit="s")
        generated[str(dataset["timestamp_column"])] = pd.date_range(start=start, periods=rows, freq=delta)

    for index, item in enumerate(numeric):
        name = str(item["name"])
        distribution = item["distribution"]
        z = latent[:, index]
        uniform = stratified_probabilities(z)
        standardized = norm.ppf(uniform)
        if distribution == "normal":
            values = float(item["mean"]) + float(item["std"]) * standardized
        elif distribution == "lognormal":
            mean = float(item["mean"])
            std = float(item["std"])
            variance = math.log1p((std / mean) ** 2) if std else 0.0
            values = np.exp(math.log(mean) - variance / 2.0 + math.sqrt(variance) * standardized)
        elif distribution == "uniform":
            values = float(item["min"]) + (float(item["max"]) - float(item["min"])) * uniform
        else:
            values = np.full(rows, float(item["value"]))
        if "min" in item:
            values = np.maximum(values, float(item["min"]))
        if "max" in item:
            values = np.minimum(values, float(item["max"]))
        if item.get("integer"):
            values = np.rint(values)
        generated[name] = apply_missingness(values, float(item.get("missing_rate", 0.0)), rng)

    for item in definitions:
        if item["kind"] not in {"categorical", "boolean"}:
            continue
        name = str(item["name"])
        sampled = rng.choice(
            np.asarray(item["values"], dtype=object),
            size=rows,
            p=np.asarray(item["probabilities"], dtype=float),
        )
        generated[name] = apply_missingness(sampled, float(item.get("missing_rate", 0.0)), rng)
    return pd.DataFrame(generated)


def dataset_card(manifest: dict[str, Any]) -> str:
    source_lines = []
    for source in manifest["sources"]:
        source_lines.append(
            f"- **{source['source_id'] or 'UNSPECIFIED'}** - {source['title'] or 'Untitled'}; "
            f"{source['organization'] or 'organization unknown'}; {source['url_or_doi'] or 'URL/DOI unknown'}; "
            f"license `{source['license'] or 'unknown'}`; status `{source['verification_status']}`."
        )
    if not source_lines:
        source_lines = ["- No verified external source was recorded; evidence tier is user-specified or unverified."]
    algorithm = manifest["algorithm"]
    return f"""# Synthetic Dataset Card

## Disclosure

This dataset is **synthetic**. It is not a record of measurements collected from a physical system, person, participant, or field experiment.

- Evidence tier: `{manifest['evidence_tier']}`
- Generation route: `{manifest['generation_route']}`
- Rows: `{manifest['rows']}`
- Seed: `{manifest['seed']}`
- Generator version: `{manifest['generator_version']}`

## Sources

{chr(10).join(source_lines)}

## Intended uses

- Simulation and software testing
- Experimental protocol development
- Teaching and reproducible method validation
- Clearly disclosed synthetic benchmarks

## Prohibited representations

Do not describe these rows as observed field measurements, collected participant data, instrument logs, or proof of real-world performance. Do not remove the disclosure columns or fabricate collection provenance.

## Method statement

"A synthetic dataset of {manifest['rows']} rows was generated with Auditable Synthetic Data v{manifest['generator_version']} using {algorithm}, random seed {manifest['seed']}, and the evidence tier `{manifest['evidence_tier']}`. Source records, generation parameters, and output hashes are retained in the accompanying manifest and source ledger. The dataset is used only for simulation or transparent method validation and is not presented as field-collected evidence."

## Limitations

Statistical fidelity does not establish field validity. Synthetic relationships can simplify real failure modes, omit unknown confounders, reproduce source bias, and inflate downstream model performance.
"""


def generate_dataset(
    output_dir: Path,
    rows: int,
    seed: int,
    profile_path: Path | None = None,
    spec_path: Path | None = None,
    source_ledger: Path | None = None,
) -> dict[str, Any]:
    if rows <= 0:
        raise ValueError("rows must be positive")
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_names = ["synthetic_data.csv", "generation_manifest.json", "dataset_card.md", "source_ledger.csv"]
    collisions = [name for name in artifact_names if (output_dir / name).exists()]
    if collisions:
        raise FileExistsError("Refusing to overwrite existing artifacts: " + ", ".join(collisions))

    rng = np.random.default_rng(seed)
    if profile_path is not None:
        profile = load_json(profile_path)
        if str(profile.get("schema_version")) != SCHEMA_VERSION:
            raise ValueError("Unsupported profile schema_version")
        collision = RESERVED_COLUMNS & set(profile.get("columns", {}))
        if collision:
            raise ValueError("Profile contains reserved disclosure columns")
        frame = profile_frame(profile, rows, rng)
        sources = list(profile.get("sources", []))
        tier = evidence_tier(sources, "reference_calibrated")
        route = "reference_calibrated"
        input_record = {"profile": str(profile_path), "profile_sha256": sha256_file(profile_path)}
        algorithm = "empirical Gaussian copula with per-column latent AR(1) dependence"
    elif spec_path is not None:
        spec = validate_spec(load_yaml(spec_path))
        frame = spec_frame(spec, rows, rng)
        sources = read_source_ledger(source_ledger)
        tier = evidence_tier(sources, "specification_driven")
        route = "specification_driven"
        input_record = {"specification": str(spec_path), "specification_sha256": sha256_file(spec_path)}
        algorithm = "parametric Gaussian copula with per-column latent AR(1) dependence"
    else:
        raise ValueError("Exactly one of profile_path or spec_path is required")

    frame.insert(0, "data_origin", "synthetic")
    frame.insert(0, "synthetic_record_id", [f"SYN-{index + 1:08d}" for index in range(rows)])
    data_path = output_dir / "synthetic_data.csv"
    frame.to_csv(data_path, index=False, encoding="utf-8")
    ledger_path = output_dir / "source_ledger.csv"
    write_source_ledger(ledger_path, sources)

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "created_at": utc_now(),
        "generator_version": VERSION,
        "data_origin": "synthetic",
        "generation_route": route,
        "evidence_tier": tier,
        "rows": rows,
        "seed": seed,
        "algorithm": algorithm,
        "input": input_record,
        "sources": sources,
        "outputs": {
            "synthetic_data": data_path.name,
            "synthetic_data_sha256": sha256_file(data_path),
            "source_ledger": ledger_path.name,
            "source_ledger_sha256": sha256_file(ledger_path),
        },
        "limitations": [
            "Statistical fidelity does not establish field validity.",
            "Synthetic data must not be represented as field-collected measurements.",
        ],
    }
    manifest_path = output_dir / "generation_manifest.json"
    write_json(manifest_path, manifest)
    card_path = output_dir / "dataset_card.md"
    card_path.write_text(dataset_card(manifest), encoding="utf-8")
    return manifest


def metric(name: str, value: float | None, threshold: float | None, details: str = "") -> dict[str, Any]:
    if value is None or not np.isfinite(value):
        status = "N/A"
        normalized = None
    else:
        normalized = float(value)
        status = "PASS" if threshold is None or normalized <= threshold else "WARN"
    return {"metric": name, "value": normalized, "threshold": threshold, "status": status, "details": details}


def total_variation(reference: pd.Series, synthetic: pd.Series) -> float | None:
    ref = reference.dropna().astype(str)
    syn = synthetic.dropna().astype(str)
    if ref.empty or syn.empty:
        return None
    categories = sorted(set(ref.unique()) | set(syn.unique()))
    ref_freq = ref.value_counts(normalize=True).reindex(categories, fill_value=0.0)
    syn_freq = syn.value_counts(normalize=True).reindex(categories, fill_value=0.0)
    return float(0.5 * np.abs(ref_freq - syn_freq).sum())


def correlation_error(reference: pd.DataFrame, synthetic: pd.DataFrame, columns: list[str]) -> float | None:
    usable = [
        name
        for name in columns
        if reference[name].dropna().nunique() > 1 and synthetic[name].dropna().nunique() > 1
    ]
    if len(usable) < 2:
        return None
    ref_latent = pd.DataFrame({name: latent_scores(reference[name]) for name in usable})
    syn_latent = pd.DataFrame({name: latent_scores(synthetic[name]) for name in usable})
    ref_corr = ref_latent.corr().to_numpy(dtype=float)
    syn_corr = syn_latent.corr().to_numpy(dtype=float)
    upper = np.triu_indices(len(usable), 1)
    values = np.abs(ref_corr[upper] - syn_corr[upper])
    values = values[np.isfinite(values)]
    return None if len(values) == 0 else float(values.mean())


def validate_disclosure(frame: pd.DataFrame) -> list[dict[str, Any]]:
    metrics: list[dict[str, Any]] = []
    origin_ok = "data_origin" in frame and bool((frame["data_origin"] == "synthetic").all())
    id_ok = "synthetic_record_id" in frame and not frame["synthetic_record_id"].isna().any()
    if id_ok:
        id_ok = bool(frame["synthetic_record_id"].is_unique)
    metrics.append(metric("disclosure.data_origin", 0.0 if origin_ok else 1.0, 0.0, "0 means valid"))
    metrics.append(metric("disclosure.synthetic_record_id", 0.0 if id_ok else 1.0, 0.0, "0 means valid"))
    return metrics


def reference_metrics(
    reference: pd.DataFrame, synthetic: pd.DataFrame, time_column: str | None
) -> list[dict[str, Any]]:
    metrics = validate_disclosure(synthetic)
    reserved = RESERVED_COLUMNS | ({time_column} if time_column else set())
    common = [name for name in reference.columns if name in synthetic.columns and name not in reserved]
    numeric_names: list[str] = []
    for name in common:
        kind = infer_kind(reference[name], name, len(reference))
        if kind == "id":
            reference_ids = set(reference[name].dropna().astype(str))
            synthetic_ids = synthetic[name].dropna().astype(str)
            regenerated = synthetic_ids.is_unique and not bool(reference_ids & set(synthetic_ids))
            metrics.append(metric(f"{name}.id_regeneration", 0.0 if regenerated else 1.0, 0.0, "0 means valid"))
        elif pd.api.types.is_numeric_dtype(reference[name]) and kind == "numeric":
            numeric_names.append(name)
            ref = pd.to_numeric(reference[name], errors="coerce")
            syn = pd.to_numeric(synthetic[name], errors="coerce")
            ref_values = ref.dropna().to_numpy(dtype=float)
            syn_values = syn.dropna().to_numpy(dtype=float)
            if len(ref_values) and len(syn_values):
                ks_value = float(ks_2samp(ref_values, syn_values).statistic)
                ref_mean = float(np.mean(ref_values))
                ref_std = float(np.std(ref_values, ddof=1)) if len(ref_values) > 1 else 0.0
                syn_mean = float(np.mean(syn_values))
                syn_std = float(np.std(syn_values, ddof=1)) if len(syn_values) > 1 else 0.0
                mean_scale = max(abs(ref_mean), ref_std, 1e-12)
                mean_error = abs(syn_mean - ref_mean) / mean_scale
                std_error = None if ref_std <= 1e-12 else abs(syn_std - ref_std) / ref_std
            else:
                ks_value = mean_error = std_error = None
            metrics.append(metric(f"{name}.ks", ks_value, THRESHOLDS["ks"]))
            metrics.append(metric(f"{name}.mean_error", mean_error, THRESHOLDS["mean_error"]))
            metrics.append(metric(f"{name}.std_error", std_error, THRESHOLDS["std_error"]))
            if time_column:
                ref_lag = lag1(ref)
                syn_lag = lag1(syn)
                lag_error = None if ref_lag is None or syn_lag is None else abs(ref_lag - syn_lag)
                metrics.append(metric(f"{name}.lag1_error", lag_error, THRESHOLDS["lag1_error"]))
        else:
            metrics.append(
                metric(
                    f"{name}.categorical_tvd",
                    total_variation(reference[name], synthetic[name]),
                    THRESHOLDS["categorical_tvd"],
                )
            )
        missing_error = abs(float(reference[name].isna().mean()) - float(synthetic[name].isna().mean()))
        metrics.append(metric(f"{name}.missing_rate_error", missing_error, THRESHOLDS["missing_rate_error"]))

    metrics.append(
        metric(
            "numeric.correlation_mae",
            correlation_error(reference, synthetic, numeric_names),
            THRESHOLDS["correlation_mae"],
        )
    )
    return metrics


def expected_moments(item: dict[str, Any]) -> tuple[float | None, float | None]:
    distribution = item["distribution"]
    if distribution in {"normal", "lognormal"}:
        return float(item["mean"]), float(item["std"])
    if distribution == "uniform":
        minimum = float(item["min"])
        maximum = float(item["max"])
        return (minimum + maximum) / 2.0, (maximum - minimum) / math.sqrt(12.0)
    return float(item["value"]), 0.0


def spec_metrics(spec: dict[str, Any], synthetic: pd.DataFrame) -> list[dict[str, Any]]:
    metrics = validate_disclosure(synthetic)
    numeric_names: list[str] = []
    for item in spec["columns"]:
        name = str(item["name"])
        if name not in synthetic.columns:
            metrics.append(metric(f"{name}.present", 1.0, 0.0, "column missing"))
            continue
        missing_error = abs(float(synthetic[name].isna().mean()) - float(item.get("missing_rate", 0.0)))
        metrics.append(metric(f"{name}.missing_rate_error", missing_error, THRESHOLDS["missing_rate_error"]))
        if item["kind"] == "numeric":
            numeric_names.append(name)
            values = pd.to_numeric(synthetic[name], errors="coerce").dropna().to_numpy(dtype=float)
            expected_mean, expected_std = expected_moments(item)
            if len(values):
                actual_mean = float(values.mean())
                actual_std = float(values.std(ddof=1)) if len(values) > 1 else 0.0
                mean_scale = max(abs(expected_mean or 0.0), expected_std or 0.0, 1e-12)
                mean_error = abs(actual_mean - float(expected_mean)) / mean_scale if expected_mean is not None else None
                std_error = (
                    None
                    if expected_std is None or expected_std <= 1e-12
                    else abs(actual_std - expected_std) / expected_std
                )
                violations = 0
                if "min" in item:
                    violations += int(np.sum(values < float(item["min"]) - 1e-12))
                if "max" in item:
                    violations += int(np.sum(values > float(item["max"]) + 1e-12))
                synthetic_lag = lag1(pd.Series(values))
                expected_lag = float(item.get("lag1", 0.0))
                lag_error = None if synthetic_lag is None or expected_std == 0 else abs(synthetic_lag - expected_lag)
            else:
                mean_error = std_error = lag_error = None
                violations = 1
            metrics.append(metric(f"{name}.mean_error", mean_error, THRESHOLDS["mean_error"]))
            metrics.append(metric(f"{name}.std_error", std_error, THRESHOLDS["std_error"]))
            metrics.append(metric(f"{name}.constraint_violations", float(violations), 0.0))
            if spec["dataset"]["mode"] == "time_series":
                metrics.append(metric(f"{name}.lag1_error", lag_error, THRESHOLDS["lag1_error"]))
        else:
            expected = pd.Series(item["values"]).repeat(
                np.maximum(1, np.rint(np.asarray(item["probabilities"]) * 10000).astype(int))
            )
            metrics.append(
                metric(
                    f"{name}.categorical_tvd",
                    total_variation(expected.reset_index(drop=True), synthetic[name]),
                    THRESHOLDS["categorical_tvd"],
                )
            )

    correlation = spec.get("correlation")
    if correlation and len(correlation["columns"]) >= 2:
        columns = correlation["columns"]
        target = np.asarray(correlation["matrix"], dtype=float)
        actual_latent = pd.DataFrame({name: latent_scores(synthetic[name]) for name in columns})
        actual = actual_latent.corr().to_numpy(dtype=float)
        upper = np.triu_indices(len(columns), 1)
        corr_error = float(np.nanmean(np.abs(target[upper] - actual[upper])))
    else:
        corr_error = None
    metrics.append(metric("numeric.correlation_mae", corr_error, THRESHOLDS["correlation_mae"]))
    return metrics


def quality_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Synthetic Data Quality Report",
        "",
        f"- Overall diagnostic status: **{report['status']}**",
        f"- Validation route: `{report['validation_route']}`",
        f"- Generated rows: `{report['rows']}`",
        "",
        "> Statistical fidelity does not establish field validity.",
        "",
        "| Metric | Value | Threshold | Status | Details |",
        "|---|---:|---:|:---:|---|",
    ]
    for item in report["metrics"]:
        value = "N/A" if item["value"] is None else f"{item['value']:.6g}"
        threshold = "N/A" if item["threshold"] is None else f"{item['threshold']:.6g}"
        details = str(item.get("details", "")).replace("|", "\\|")
        lines.append(f"| `{item['metric']}` | {value} | {threshold} | {item['status']} | {details} |")
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "PASS means only that the configured diagnostic is within its warning threshold. It does not show that the synthetic data came from a real experiment or that a downstream model will generalize to field conditions.",
            "",
        ]
    )
    return "\n".join(lines)


def validate_dataset(
    synthetic_path: Path,
    output_dir: Path,
    reference_path: Path | None = None,
    spec_path: Path | None = None,
    time_column: str | None = None,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "quality_report.json"
    markdown_path = output_dir / "quality_report.md"
    if json_path.exists() or markdown_path.exists():
        raise FileExistsError("Refusing to overwrite an existing quality report")
    synthetic = pd.read_csv(synthetic_path)
    if reference_path is not None:
        reference = pd.read_csv(reference_path)
        metrics = reference_metrics(reference, synthetic, time_column)
        route = "reference_calibrated"
        input_hash = sha256_file(reference_path)
    elif spec_path is not None:
        spec = validate_spec(load_yaml(spec_path))
        metrics = spec_metrics(spec, synthetic)
        route = "specification_driven"
        input_hash = sha256_file(spec_path)
    else:
        raise ValueError("Exactly one of reference_path or spec_path is required")
    status = "WARN" if any(item["status"] == "WARN" for item in metrics) else "PASS"
    report = {
        "schema_version": SCHEMA_VERSION,
        "created_at": utc_now(),
        "validation_route": route,
        "synthetic_sha256": sha256_file(synthetic_path),
        "validation_input_sha256": input_hash,
        "rows": int(len(synthetic)),
        "status": status,
        "thresholds": THRESHOLDS,
        "metrics": metrics,
        "disclaimer": "Statistical fidelity does not establish field validity.",
    }
    write_json(json_path, report)
    markdown_path.write_text(quality_markdown(report), encoding="utf-8")
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate reproducible, explicitly labeled synthetic tabular or time-series data."
    )
    parser.add_argument("--version", action="version", version=VERSION)
    subparsers = parser.add_subparsers(dest="command", required=True)

    profile_parser = subparsers.add_parser("profile", help="Profile an authorized reference CSV")
    profile_parser.add_argument("--input", required=True, type=Path)
    profile_parser.add_argument("--output", required=True, type=Path)
    profile_parser.add_argument("--time-column")
    profile_parser.add_argument("--source-ledger", type=Path)

    generate_parser = subparsers.add_parser("generate", help="Generate a labeled synthetic dataset")
    source_group = generate_parser.add_mutually_exclusive_group(required=True)
    source_group.add_argument("--profile", type=Path)
    source_group.add_argument("--spec", type=Path)
    generate_parser.add_argument("--source-ledger", type=Path)
    generate_parser.add_argument("--rows", type=int, required=True)
    generate_parser.add_argument("--seed", type=int, required=True)
    generate_parser.add_argument("--output-dir", type=Path, required=True)

    validate_parser = subparsers.add_parser("validate", help="Validate a synthetic dataset")
    validation_group = validate_parser.add_mutually_exclusive_group(required=True)
    validation_group.add_argument("--reference", type=Path)
    validation_group.add_argument("--spec", type=Path)
    validate_parser.add_argument("--synthetic", type=Path, required=True)
    validate_parser.add_argument("--time-column")
    validate_parser.add_argument("--output-dir", type=Path, required=True)
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        if args.command == "profile":
            payload = profile_csv(args.input, args.output, args.time_column, args.source_ledger)
            result = {"profile": str(args.output), "evidence_tier": payload["evidence_tier"]}
        elif args.command == "generate":
            if args.profile is not None and args.source_ledger is not None:
                raise ValueError("--source-ledger is stored in the profile and cannot be combined with --profile")
            payload = generate_dataset(
                args.output_dir,
                args.rows,
                args.seed,
                profile_path=args.profile,
                spec_path=args.spec,
                source_ledger=args.source_ledger,
            )
            result = {"output_dir": str(args.output_dir), "evidence_tier": payload["evidence_tier"]}
        else:
            payload = validate_dataset(
                args.synthetic,
                args.output_dir,
                reference_path=args.reference,
                spec_path=args.spec,
                time_column=args.time_column,
            )
            result = {"quality_report": str(args.output_dir / "quality_report.json"), "status": payload["status"]}
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (FileNotFoundError, FileExistsError, KeyError, TypeError, ValueError, yaml.YAMLError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
