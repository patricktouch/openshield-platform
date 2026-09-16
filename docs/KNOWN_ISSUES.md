# Known issues and release blockers

These are local backlog identifiers, not issues already created on GitHub. All remain open. P0 blocks a defensible deployment baseline; P1 blocks the relevant feature/release claim. Acceptance criteria are proposed tests, not completed results.

## OS-001 | P0 | Select and provision an explicit EL9 Python runtime

The installed service uses /usr/bin/python3; active annotations require Python 3.10+ behavior. No virtual environment is provisioned.

Evidence: `backend/main.py:2560`, `packaging/original/openshield.service.txt:11`, `backend/requirements.txt:1`.

**Acceptance:** On a disposable CentOS Stream 9 VM, record the OS build, use an explicit tested interpreter (Python 3.12 is a proposed target), build a dedicated environment, and start the app without relying on system Python modifications.

## OS-002 | P0 | Resolve and lock application dependencies

Six unpinned requirements are supplied, but the RPM and setup helper do not install them. The original working dependency versions are unknown.

Evidence: `backend/requirements.txt:1`, `packaging/original/openshield-setup.sh.txt:1`.

**Acceptance:** Obtain the working server dependency inventory; resolve a reviewed target-specific lock with hashes; rebuild an empty environment from that lock; record dependency/security review results.

## OS-003 | P0 | Complete schema and migration ownership

compliance_assessments, compliance_results and windows_agent_reports are referenced but absent from init_db; no migrations are shipped.

Evidence: `backend/main.py:43`, `backend/main.py:1485`, `backend/main.py:2673`.

**Acceptance:** Create all required schema from an empty database, test upgrade from a sanitized prior schema, and test assessment/report/agent workflows with synthetic fixtures.

## OS-004 | P0 | Protect management, scan and report APIs

The recovered app does not supply general management authentication; the bearer-token check is limited to the Windows-report route.

Evidence: `backend/main.py:23`, `backend/main.py:2558`.

**Acceptance:** Unauthenticated clients cannot access management functions or initiate scans; define role/authorization and browser-CSRF protections; enforce authorized-target policy server-side.

## OS-005 | P0 | Define private ingress and TLS termination

The shipped service binds 0.0.0.0:8443 without TLS options. No proxy configuration is provided.

Evidence: `packaging/original/openshield.service.txt:11`.

**Acceptance:** Keep app ingress private/loopback as designed; terminate TLS explicitly; verify no direct public cleartext path exists. Record actual network and certificate tests.

## OS-006 | P1 | Provision scanners and verify both SSH hops

The private-key path and remote tools are expected but not provisioned. AutoAddPolicy and nested StrictHostKeyChecking=no weaken identity checks.

Evidence: `backend/main.py:26`, `backend/main.py`.

**Acceptance:** Document scanner prerequisites and least privilege; enroll trusted host keys; reject an unknown or changed key; test command validation using authorized lab targets only.

## OS-007 | P1 | Make GenAI optional and provider selection truthful

Setup offers Gemini, OpenAI and None; the active backend implements the Gemini path but does not consume the selection variables consistently.

Evidence: `packaging/original/openshield-setup.sh.txt:16`, `backend/main.py:2143`.

**Acceptance:** None causes no cloud calls, no key requirement, and no optional-SDK import failure. Every advertised provider has mocked tests. Limit or remove unsupported options and redact submitted data.

## OS-008 | P1 | Complete or explicitly defer the Windows agent

The 80-line PowerShell file handles configuration only; no collection/report-submission loop is present.

Evidence: `agents/windows/openshield-agent.ps1:1`.

**Acceptance:** Either demonstrate inventory collection, enrollment, transport and report persistence in an authorized Windows lab, or mark the agent out of scope in the UI and capstone claims.

## OS-009 | P1 | Implement EL9 target assessment semantics

The Linux update assessment runs apt-get -s upgrade; this is not an EL9 update assessment.

Evidence: `backend/main.py`.

**Acceptance:** Detect supported target OS types; use distribution-appropriate assessment logic and fixtures; unsupported systems return an explicit unsupported result.

## OS-010 | P1 | Rebuild and sign a clean source-derived RPM

The supplied RPM is unsigned, labeled el10, contains 51 development/backup candidates, and lacks a build spec or authenticated source reference.

Evidence: `provenance/original-audit/metadata.json`, `provenance/excluded-files.json`.

**Acceptance:** Commit a reviewed spec and allowlist, build in an isolated EL9 builder from an exact commit, inspect contents/scriptlets, sign with a team release key, and verify install/upgrade/uninstall in disposable VMs.

## OS-011 | P0 | Resolve source attribution and architecture decision

The existing repository describes Faraday, while this RPM provides an independent FastAPI/SQLite application. RPM license metadata is Proprietary; original author/source history is not established.

Evidence: `docs/ARCHITECTURE_DECISION_DRAFT.md`, `docs/ATTRIBUTION.md`.

**Acceptance:** Team records the source author, any upstream origins, authorized distribution terms, source-of-truth branch, and whether OpenShield replaces, complements, or is compared with Faraday. Update professor-facing claims accordingly.
