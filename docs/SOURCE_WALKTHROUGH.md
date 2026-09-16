# Source walkthrough: imported snapshot

Method: static text/AST inspection. No route was called and no function was executed. The active file is `backend/main.py`: 4,501 lines, 40 top-level functions, and 26 explicit HTTP route decorators. Framework-generated documentation routes are not included in that count. The templates are server-rendered Jinja HTML, not a separate JavaScript application.

## Observed components and flow

A browser reaches FastAPI/Uvicorn. FastAPI uses SQLite for assets, scanners, scans, findings and credential-profile metadata. Paramiko connects to registered remote Kali scanners; remote tools assess authorized targets and return output which is parsed/stored and used in management views. A Gemini client is present in the guided-assessment path. A Windows-report API is present, but the shipped Windows script only handles configuration.

This is an observed code structure, not a validated network diagram or proof that every path works. No Faraday/PostgreSQL/Redis application integration is demonstrated in the active recovered backend.

| Area | Snapshot lines in `backend/main.py` | Review focus |
|---|---:|---|
| App and path configuration | 1-30 | Imports, fixed DB/key paths, working directory |
| SQLite schema | 33-166 | Eight created tables; missing report/compliance schema |
| Database query helpers | 170-303 | Connection ownership and data access |
| Scan output parsers | 307-518 | Fixtures needed for valid/malformed tool output |
| Dashboard/health | 522-582 | Health is not proof of all workflows |
| Scanner registration/testing | 585-723 | SSH identity, timeouts, credentials, tool availability |
| Assets/tool pages | 727-1371 | Input checks and server-side target authorization |
| Executive and compliance paths | 1375-2140 | Missing schema, data provenance, error handling |
| Guided assessment/GenAI | 2143-2553 | Optional providers and data egress |
| Windows reporting | 2558-2725 | Authentication, schema and incomplete agent |
| Individual tool execution | 2730-3580 | Command building, parsing, failure states |
| Scan orchestration | 3583-4076 | Job lifecycle and remote execution |
| Findings and scan details | 4079-4333 | Evidence-to-finding traceability |
| Credential profiles | 4337-4484 | File references, secret boundaries |

`provenance/source-map.json` provides exact function and route names, not guessed modules. Do not split the 4,501-line file immediately: first preserve it, then add characterization tests for pure parsing/formatting functions, then isolate side effects, then refactor one concern per pull request.

## Runtime state that is not source

The code expects `/var/lib/openshield/openshield.db` and `/var/lib/openshield/id_ed25519`; the service reads `/etc/openshield/openshield.env`. None of those live resources is included. Keep private keys, tokens, API keys, scan output, target inventories and databases outside Git. A sanitized schema export is different from a live database export.

## Schema observed

Created by `init_db`: assets, scanners, scans, scan_results, discovered_services, findings, authentication_profiles, credential_profiles.

Referenced by additional workflows without matching schema creation: compliance_assessments, compliance_results, windows_agent_reports. Obtain the intended schema from the author instead of guessing columns from only one query.

## Recovery limits

The RPM recovers deployed source bytes, not the original source history, author identities, build recipe, CI pipeline, source assets not packaged, working virtual environment, migration history or a dependency lock. Those are still needed from the teammate or must be reconstructed and validated explicitly.
