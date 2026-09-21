# OpenShield Database Schema Reconstruction

## Finding

The recovered active backend references three SQLite tables that are not
created by `init_db()`:

- `compliance_assessments`
- `compliance_results`
- `windows_agent_reports`

Historical copies recovered from the supplied RPM were also searched.

Recovered backups create the same original eight tables:

- assets
- scanners
- scans
- scan_results
- discovered_services
- findings
- authentication_profiles
- credential_profiles

No recovered historical version contains `CREATE TABLE` statements for the
three missing tables.

Therefore, this appears to be a longstanding implementation gap rather than
a regression introduced only in the final RPM build.

## Observed Schema Requirements

### compliance_assessments

Observed columns:

- id
- scan_id
- asset_id
- framework
- benchmark
- benchmark_level
- assessment_scope
- total_checks
- passed_checks
- failed_checks
- not_applicable_checks
- error_checks
- score
- created_at

Observed relationships:

- `scan_id` references `scans.id`
- `asset_id` references `assets.id`

### compliance_results

Observed columns:

- assessment_id
- control_id
- title
- status
- severity
- evidence
- remediation
- created_at

Observed relationship:

- `assessment_id` references `compliance_assessments.id`

Observed statuses include:

- FAIL
- ERROR

### windows_agent_reports

Observed columns:

- hostname
- ip_address
- agent_version
- os_caption
- os_version
- os_build
- raw_json
- collected_at

## Reconstruction Policy

The repair will use only columns and relationships demonstrated by recovered
application code.

Constraints, uniqueness rules, defaults, indexes, and foreign-key behavior
will not be invented unless required by demonstrated application behavior.

A fresh SQLite database test must pass before the repaired schema is merged.

## Validation Result

The reconstructed schema was validated against both an in-memory SQLite
database and a clean OpenShield database on the CentOS Stream 10 reproduction
VM.

### Unit Validation

Before the repair:

- 14 existing repository tests passed.
- The new database characterization test failed.
- The failure identified three missing tables:
  - `compliance_assessments`
  - `compliance_results`
  - `windows_agent_reports`

After the repair:

- both database-schema tests passed
- all 16 repository tests passed

### Fresh Database Validation

The existing OpenShield database was preserved and removed from the active
database path.

OpenShield was then started with no active database present.

`init_db()` created a fresh SQLite database containing all 11 required
application tables:

- assets
- authentication_profiles
- compliance_assessments
- compliance_results
- credential_profiles
- discovered_services
- findings
- scan_results
- scanners
- scans
- windows_agent_reports

The reconstructed table columns were independently inspected using SQLite
`PRAGMA table_info`.

### Application Regression Validation

After fresh database initialization:

- `openshield.service` started successfully
- listener remained restricted to `127.0.0.1:8443`
- `/health` returned healthy
- dashboard returned HTTP 200
- repository smoke test passed
- smoke-test exit status was 0

The service was stopped after validation.
