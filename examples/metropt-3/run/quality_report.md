# Synthetic Data Quality Report

- Overall diagnostic status: **PASS**
- Validation route: `reference_calibrated`
- Generated rows: `5000`

> Statistical fidelity does not establish field validity.

| Metric | Value | Threshold | Status | Details |
|---|---:|---:|:---:|---|
| `disclosure.data_origin` | 0 | 0 | PASS | 0 means valid |
| `disclosure.synthetic_record_id` | 0 | 0 | PASS | 0 means valid |
| `TP2.ks` | 0.000994536 | 0.15 | PASS |  |
| `TP2.mean_error` | 6.92155e-06 | 0.1 | PASS |  |
| `TP2.std_error` | 8.46517e-05 | 0.15 | PASS |  |
| `TP2.lag1_error` | 0.0332281 | 0.1 | PASS |  |
| `TP2.missing_rate_error` | 0 | 0.02 | PASS |  |
| `TP3.ks` | 0.00100192 | 0.15 | PASS |  |
| `TP3.mean_error` | 1.87559e-05 | 0.1 | PASS |  |
| `TP3.std_error` | 0.00205302 | 0.15 | PASS |  |
| `TP3.lag1_error` | 0.00172023 | 0.1 | PASS |  |
| `TP3.missing_rate_error` | 0 | 0.02 | PASS |  |
| `H1.ks` | 0.000998327 | 0.15 | PASS |  |
| `H1.mean_error` | 3.15571e-05 | 0.1 | PASS |  |
| `H1.std_error` | 8.6543e-05 | 0.15 | PASS |  |
| `H1.lag1_error` | 0.00614403 | 0.1 | PASS |  |
| `H1.missing_rate_error` | 0 | 0.02 | PASS |  |
| `DV_pressure.ks` | 0.000990874 | 0.15 | PASS |  |
| `DV_pressure.mean_error` | 0.000921592 | 0.1 | PASS |  |
| `DV_pressure.std_error` | 0.0247726 | 0.15 | PASS |  |
| `DV_pressure.lag1_error` | 0.0567092 | 0.1 | PASS |  |
| `DV_pressure.missing_rate_error` | 0 | 0.02 | PASS |  |
| `Reservoirs.ks` | 0.000992535 | 0.15 | PASS |  |
| `Reservoirs.mean_error` | 1.08412e-05 | 0.1 | PASS |  |
| `Reservoirs.std_error` | 0.000749332 | 0.15 | PASS |  |
| `Reservoirs.lag1_error` | 0.00198486 | 0.1 | PASS |  |
| `Reservoirs.missing_rate_error` | 0 | 0.02 | PASS |  |
| `Oil_temperature.ks` | 0.000998692 | 0.15 | PASS |  |
| `Oil_temperature.mean_error` | 2.54142e-05 | 0.1 | PASS |  |
| `Oil_temperature.std_error` | 0.00157133 | 0.15 | PASS |  |
| `Oil_temperature.lag1_error` | 0.00157943 | 0.1 | PASS |  |
| `Oil_temperature.missing_rate_error` | 0 | 0.02 | PASS |  |
| `Flowmeter.ks` | 0.000985373 | 0.15 | PASS |  |
| `Flowmeter.mean_error` | 3.82837e-05 | 0.1 | PASS |  |
| `Flowmeter.std_error` | 0.000817837 | 0.15 | PASS |  |
| `Flowmeter.lag1_error` | 0.0127899 | 0.1 | PASS |  |
| `Flowmeter.missing_rate_error` | 0 | 0.02 | PASS |  |
| `Motor_current.ks` | 0.00100133 | 0.15 | PASS |  |
| `Motor_current.mean_error` | 0.000514986 | 0.1 | PASS |  |
| `Motor_current.std_error` | 0.0014117 | 0.15 | PASS |  |
| `Motor_current.lag1_error` | 0.0175739 | 0.1 | PASS |  |
| `Motor_current.missing_rate_error` | 0 | 0.02 | PASS |  |
| `COMP.categorical_tvd` | 0.0010038 | 0.1 | PASS |  |
| `COMP.missing_rate_error` | 0 | 0.02 | PASS |  |
| `DV_eletric.categorical_tvd` | 0.0103932 | 0.1 | PASS |  |
| `DV_eletric.missing_rate_error` | 0 | 0.02 | PASS |  |
| `Towers.categorical_tvd` | 0.00144712 | 0.1 | PASS |  |
| `Towers.missing_rate_error` | 0 | 0.02 | PASS |  |
| `MPG.categorical_tvd` | 0.000196197 | 0.1 | PASS |  |
| `MPG.missing_rate_error` | 0 | 0.02 | PASS |  |
| `LPS.categorical_tvd` | 0.000410375 | 0.1 | PASS |  |
| `LPS.missing_rate_error` | 0 | 0.02 | PASS |  |
| `Pressure_switch.categorical_tvd` | 0 | 0.1 | PASS |  |
| `Pressure_switch.missing_rate_error` | 0 | 0.02 | PASS |  |
| `Oil_level.categorical_tvd` | 0 | 0.1 | PASS |  |
| `Oil_level.missing_rate_error` | 0 | 0.02 | PASS |  |
| `Caudal_impulses.categorical_tvd` | 0.00046872 | 0.1 | PASS |  |
| `Caudal_impulses.missing_rate_error` | 0 | 0.02 | PASS |  |
| `gpsLong.ks` | 0.000982556 | 0.15 | PASS |  |
| `gpsLong.mean_error` | 0.000432055 | 0.1 | PASS |  |
| `gpsLong.std_error` | 0.0018064 | 0.15 | PASS |  |
| `gpsLong.lag1_error` | 0.00548581 | 0.1 | PASS |  |
| `gpsLong.missing_rate_error` | 0 | 0.02 | PASS |  |
| `gpsLat.ks` | 0.00100088 | 0.15 | PASS |  |
| `gpsLat.mean_error` | 0.000437208 | 0.1 | PASS |  |
| `gpsLat.std_error` | 0.00181623 | 0.15 | PASS |  |
| `gpsLat.lag1_error` | 0.00647526 | 0.1 | PASS |  |
| `gpsLat.missing_rate_error` | 0 | 0.02 | PASS |  |
| `gpsSpeed.ks` | 0.000972621 | 0.15 | PASS |  |
| `gpsSpeed.mean_error` | 0.00419464 | 0.1 | PASS |  |
| `gpsSpeed.std_error` | 0.0293748 | 0.15 | PASS |  |
| `gpsSpeed.lag1_error` | 0.0239814 | 0.1 | PASS |  |
| `gpsSpeed.missing_rate_error` | 0 | 0.02 | PASS |  |
| `gpsQuality.categorical_tvd` | 0.00232147 | 0.1 | PASS |  |
| `gpsQuality.missing_rate_error` | 0 | 0.02 | PASS |  |
| `numeric.correlation_mae` | 0.0921181 | 0.1 | PASS |  |

## Interpretation

PASS means only that the configured diagnostic is within its warning threshold. It does not show that the synthetic data came from a real experiment or that a downstream model will generalize to field conditions.
