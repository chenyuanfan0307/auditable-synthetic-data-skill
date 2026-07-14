# Source Verification and Research Integrity

## Source priority

Use sources in this order:

1. Official standards bodies or regulators: ISO, IEC, IEEE, ASTM, NIST, national standards portals, or the relevant regulator.
2. First-party repositories with stable records: Zenodo, Figshare, government portals, NASA, UCI, or an institutional repository.
3. Peer-reviewed papers and official project pages that describe the dataset or experiment.
4. Secondary summaries only as leads.

## Verification procedure

For every candidate:

1. Open the authoritative record rather than relying on a search snippet.
2. Match the title, organization or authors, version/date, and stable URL or DOI.
3. Record the license and access conditions. Do not infer a license from public visibility.
4. Record only variables, limits, protocols, and clauses actually supported by the source.
5. Mark the row `verified` only when identity and license are confirmed. Otherwise use `unverified` or `blocked`.
6. Store an access date and concise note describing what the source supports.

Use these `source_ledger.csv` fields exactly:

`source_id, source_type, title, organization, url_or_doi, version_or_date, license, access_date, variables_supported, constraints_supported, verification_status, notes`

Allowed source types are `standard`, `dataset`, `case`, and `paper`. Allowed statuses are `verified`, `unverified`, and `blocked`.

## Standards access boundary

- Do not reproduce paid or copyrighted standards in full.
- If only metadata is public, record the identifier and version but leave unsupported clause details blank.
- Ask the user for an authorized copy when clause-level extraction is necessary.
- Distinguish mandatory limits from examples, guidance, and observed dataset ranges.

## Evidence tiers

- `verified_reference`: A reference CSV is profiled and at least one verified, licensed dataset source is recorded.
- `unverified_reference`: A CSV is profiled without sufficient source or license verification.
- `evidence_informed_specification`: A specification is supported by at least one verified standard or dataset, but no reference CSV is calibrated.
- `user_specified`: Values come from the user's stated assumptions only.

Never upgrade a tier because generated data look realistic or produce strong downstream metrics.
