from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "auditable-synthetic-data" / "scripts" / "synthetic_data.py"
SPEC = importlib.util.spec_from_file_location("synthetic_data", SCRIPT)
assert SPEC and SPEC.loader
synthetic_data = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(synthetic_data)


def write_reference(path: Path, rows: int = 800) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    pressure = np.empty(rows)
    temperature = np.empty(rows)
    pressure[0] = 500.0
    temperature[0] = 35.0
    innovations = rng.multivariate_normal([0.0, 0.0], [[1.0, 0.45], [0.45, 1.0]], size=rows)
    for index in range(1, rows):
        pressure[index] = 500.0 + 0.75 * (pressure[index - 1] - 500.0) + 4.0 * innovations[index, 0]
        temperature[index] = 35.0 + 0.65 * (temperature[index - 1] - 35.0) + innovations[index, 1]
    frame = pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=rows, freq="min", tz="UTC"),
            "device_id": [f"PUMP-{index:05d}" for index in range(rows)],
            "pressure_kpa": pressure,
            "temperature_c": temperature,
            "running": rng.choice([0, 1], size=rows, p=[0.08, 0.92]),
            "constant_limit": 10.0,
        }
    )
    frame.loc[::50, "temperature_c"] = np.nan
    frame.to_csv(path, index=False)
    return frame


def write_ledger(path: Path, status: str = "verified", license_name: str = "CC BY 4.0") -> None:
    pd.DataFrame(
        [
            {
                "source_id": "SRC-001",
                "source_type": "dataset",
                "title": "Reference sensor dataset",
                "organization": "Example Repository",
                "url_or_doi": "https://example.org/dataset",
                "version_or_date": "1.0",
                "license": license_name,
                "access_date": "2026-07-14",
                "variables_supported": "pressure; temperature; running",
                "constraints_supported": "observed ranges",
                "verification_status": status,
                "notes": "Test fixture metadata",
            }
        ],
        columns=synthetic_data.LEDGER_COLUMNS,
    ).to_csv(path, index=False)


def write_spec(path: Path, constant: bool = False) -> dict:
    columns = [
        {
            "name": "pressure_kpa",
            "kind": "numeric",
            "distribution": "normal",
            "mean": 500.0,
            "std": 8.0,
            "min": 470.0,
            "max": 530.0,
            "lag1": 0.8,
            "missing_rate": 0.01,
        },
        {
            "name": "state",
            "kind": "categorical",
            "values": ["idle", "running"],
            "probabilities": [0.1, 0.9],
        },
    ]
    if constant:
        columns.append(
            {"name": "constant_limit", "kind": "numeric", "distribution": "constant", "value": 10.0}
        )
    payload = {
        "schema_version": "1.0",
        "dataset": {
            "name": "test-sensors",
            "mode": "time_series",
            "timestamp_column": "timestamp",
            "start": "2026-01-01T00:00:00Z",
            "frequency_seconds": 60,
        },
        "columns": columns,
    }
    path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")
    return payload


def test_profile_generate_validate_reference_is_reproducible(tmp_path: Path) -> None:
    reference_path = tmp_path / "reference.csv"
    reference = write_reference(reference_path)
    ledger_path = tmp_path / "source_ledger.csv"
    write_ledger(ledger_path)
    profile_path = tmp_path / "reference_profile.json"

    profile = synthetic_data.profile_csv(reference_path, profile_path, "timestamp", ledger_path)

    assert profile["evidence_tier"] == "verified_reference"
    assert profile["input"]["sha256"] == synthetic_data.sha256_file(reference_path)
    assert profile["columns"]["pressure_kpa"]["kind"] == "numeric"
    assert profile["columns"]["device_id"]["kind"] == "id"
    assert profile["columns"]["constant_limit"]["constant"] is True

    first = tmp_path / "run-first"
    second = tmp_path / "run-second"
    different = tmp_path / "run-different"
    synthetic_data.generate_dataset(first, 5000, 77, profile_path=profile_path)
    synthetic_data.generate_dataset(second, 5000, 77, profile_path=profile_path)
    synthetic_data.generate_dataset(different, 5000, 78, profile_path=profile_path)

    first_csv = (first / "synthetic_data.csv").read_bytes()
    assert first_csv == (second / "synthetic_data.csv").read_bytes()
    assert first_csv != (different / "synthetic_data.csv").read_bytes()

    generated = pd.read_csv(first / "synthetic_data.csv")
    assert generated["data_origin"].eq("synthetic").all()
    assert generated["synthetic_record_id"].is_unique
    assert generated["device_id"].str.startswith("device_id-SYN-").all()
    assert generated["constant_limit"].eq(10.0).all()
    intervals = pd.to_datetime(generated["timestamp"], utc=True).diff().dt.total_seconds().dropna()
    assert intervals.eq(60.0).all()
    assert json.loads((first / "generation_manifest.json").read_text(encoding="utf-8"))["evidence_tier"] == "verified_reference"

    report = synthetic_data.validate_dataset(
        first / "synthetic_data.csv",
        first,
        reference_path=reference_path,
        time_column="timestamp",
    )
    assert report["status"] == "PASS"
    assert any(item["status"] == "N/A" for item in report["metrics"] if "constant_limit" in item["metric"])
    assert len(reference) == 800


def test_spec_generation_preserves_constraints_and_disclosure(tmp_path: Path) -> None:
    spec_path = tmp_path / "spec.yaml"
    write_spec(spec_path, constant=True)
    output = tmp_path / "run"

    manifest = synthetic_data.generate_dataset(output, 5000, 101, spec_path=spec_path)
    report = synthetic_data.validate_dataset(output / "synthetic_data.csv", output, spec_path=spec_path)
    frame = pd.read_csv(output / "synthetic_data.csv")

    assert manifest["evidence_tier"] == "user_specified"
    assert report["status"] == "PASS"
    assert frame["pressure_kpa"].dropna().between(470.0, 530.0).all()
    assert frame["constant_limit"].eq(10.0).all()
    assert set(frame["data_origin"]) == {"synthetic"}


def test_verified_standard_marks_spec_as_evidence_informed(tmp_path: Path) -> None:
    spec_path = tmp_path / "spec.yaml"
    write_spec(spec_path)
    ledger_path = tmp_path / "source_ledger.csv"
    write_ledger(ledger_path)
    table = pd.read_csv(ledger_path)
    table.loc[0, "source_type"] = "standard"
    table.to_csv(ledger_path, index=False)

    manifest = synthetic_data.generate_dataset(
        tmp_path / "run", 100, 5, spec_path=spec_path, source_ledger=ledger_path
    )

    assert manifest["evidence_tier"] == "evidence_informed_specification"


def test_unverified_reference_cannot_upgrade_evidence_tier(tmp_path: Path) -> None:
    reference_path = tmp_path / "reference.csv"
    write_reference(reference_path, rows=100)
    ledger_path = tmp_path / "source_ledger.csv"
    write_ledger(ledger_path, status="unverified", license_name="")
    profile_path = tmp_path / "profile.json"

    profile = synthetic_data.profile_csv(reference_path, profile_path, "timestamp", ledger_path)

    assert profile["evidence_tier"] == "unverified_reference"


def test_verified_source_requires_license_and_identity(tmp_path: Path) -> None:
    ledger_path = tmp_path / "source_ledger.csv"
    write_ledger(ledger_path, status="verified", license_name="")

    with pytest.raises(ValueError, match="cannot be verified"):
        synthetic_data.read_source_ledger(ledger_path)


def test_generation_refuses_overwrite(tmp_path: Path) -> None:
    spec_path = tmp_path / "spec.yaml"
    write_spec(spec_path)
    output = tmp_path / "run"
    synthetic_data.generate_dataset(output, 100, 1, spec_path=spec_path)

    with pytest.raises(FileExistsError, match="Refusing to overwrite"):
        synthetic_data.generate_dataset(output, 100, 1, spec_path=spec_path)


def test_reserved_disclosure_columns_are_rejected(tmp_path: Path) -> None:
    spec_path = tmp_path / "spec.yaml"
    payload = write_spec(spec_path)
    payload["columns"].append(
        {"name": "data_origin", "kind": "categorical", "values": ["real"], "probabilities": [1.0]}
    )
    spec_path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")

    with pytest.raises(ValueError, match="reserved disclosure"):
        synthetic_data.validate_spec(synthetic_data.load_yaml(spec_path))
