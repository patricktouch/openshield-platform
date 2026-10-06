# OpenShield baseline and functional validation plan

**Status:** Proposed, not an execution log.  
**Owner:** Patrick (functional validation).  
**Support:** Herbert (tool fitness); Anshuman (platform implementation).  
**Scope starts:** September 21-27, 2026.  
**Rule:** Characterize a fixed revision before making more product changes.

## 1. Objective

Answer: What can this particular OpenShield baseline do reliably, where does
it fail, and what evidence supports a narrowly scoped demonstration?

A working dashboard is a prerequisite, not the acceptance criterion for a
security-assessment product. Separate service availability, scanner behavior,
backend integration, user workflow, and operational safety.

## 2. Entry conditions

The database PR must be reviewed and merged, the selected commit recorded,
and the corresponding deployed source/configuration identified. Preserve the
original RPM provenance. Create a VM rollback checkpoint and a recoverable
backup of relevant state. A snapshot on the same SSD is not a substitute for
an independently stored backup.

Use an isolated lab, no patient data, no production credentials, no clinical
systems as test targets, and no cloud-AI requirement. Loopback/SSH access
protects ingress but does not stop backend scanning or outbound data sharing.
Prove test-network boundaries separately before any scan-enabled action.

For active scanning, approve an exact target allowlist, tool/profile/version,
rate and timeout limits, test window, prohibited actions, and stop contact.
Use an isolated non-production target. NIST SP 800-115 provides assessment-plan
and rules-of-engagement guidance for scope, authorization, risk, and handling
of sensitive evidence [R1].

## 3. Test result vocabulary

- PASS: observed behavior meets the stated expectation for this test/run.
- FAIL: test ran and observed behavior differs from expectation.
- BLOCKED: prerequisite prevents execution; not a pass and not a clean scan.
- NOT RUN: planned but not executed.
- NOT APPLICABLE: justified exclusion approved for this baseline.

A failure does not invalidate useful evidence. Keep the original observation,
open a defect, have the owner repair it in a separate change, and retest the
new revision under a new run identifier. Do not fix code midway through a
baseline run and report a single undifferentiated result.

## 4. Phase A: base-level characterization, without live scanning

Every row starts NOT RUN for the new, commit-pinned baseline cycle. Earlier
screenshots may be cited as prior evidence but do not silently satisfy a new
run or an expanded test definition.

| ID | Test and method | Pass criterion | Evidence |
|---|---|---|---|
| BL-01 | Identify commit, deployed source SHA-256, venv versions, service drop-in, database starting state | Source/configuration match recorded baseline; differences explicitly listed | Revision and deployment manifest |
| BL-02 | Start/stop/restart application; run existing unit and smoke tests | Defined checks pass; service stops; no false success after a failed step | Full output, exit codes, service journal |
| BL-03 | Inspect all IPv4/IPv6 application listeners, use SSH forward, attempt direct access from designated lab workstation | Only intended loopback listener; tunnel works; unauthorized direct ingress unavailable | Listener details plus connectivity tests; a timeout alone is insufficient |
| BL-04 | Inspect dashboard with empty database and no completed scans | State says Not assessed/Insufficient data; no unsupported assurance from zero findings | Screenshot and observed text; log present 100/100 behavior as an issue |
| BL-05 | Open intended non-executing pages with empty data | Pages render or clearly explain prerequisite; no unhandled 500; no automatic scan/provider call | Route/action, status, screenshot, logs |
| BL-06 | Create one synthetic asset; attempt duplicate and missing/invalid fields without starting a scan | Accepted record has correct fields; invalid inputs rejected predictably; no unintended duplicate or crash | Input/expected/actual and stored result |
| BL-07 | Restart and reboot with synthetic records present | Data persists; current disabled-at-boot policy remains explicit; manual start restores UI | Before/after rows and service state |
| BL-08 | Back up and restore into a separate disposable instance | Restored records, counts, relationships and key views agree; original unchanged | Backup hash and restore comparison |
| BL-09 | Initialize a disposable database twice; upgrade a copy of old eight-table schema with synthetic records | Eleven required tables present; no duplicate schema or lost pre-existing records | Before/after schema and row comparison |
| BL-10 | Exercise compliance write/read/report paths with synthetic values through intended code path | Values, types, timestamps, relationships and displayed results round-trip correctly | Inputs, DB results, report/view |
| BL-11 | Test absent scanner/prerequisite using a fixture or isolated unreachable lab endpoint | Explicit bounded failure or prerequisite error; no permanent Running state or false clean result | State transitions and logs |
| BL-12 | Check GenAI-disabled behavior using controlled egress observation/mocks | No provider call or key requirement in disabled workflow | Config and outbound/mock trace, no secrets |

BL-05 excludes scan buttons, agent enrollment, AI generation, configuration
execution and other side-effecting actions until their prerequisites are
approved. Synthetic record changes must occur only in the test database.

For BL-09/BL-10, record actual application-connection foreign-key state and
exercise invalid references safely in disposable data. Do not blindly enable
foreign keys in production or assume a separate inspection connection proves
the application's behavior. SQLite enforcement is per connection [R3].

## 5. Phase B: validate one tool and its integration

Herbert selects and documents one version/profile first. A candidate is a
small, bounded service-discovery assessment, but do not assume its OpenShield
adapter produces findings or reports until demonstrated. A discovered open
port is not automatically a vulnerability. Define an approved policy deviation
or other verifiable condition before assigning meaning to the result.

| ID | Test | Acceptance and evidence |
|---|---|---|
| TOOL-01 | Run selected tool against one authorized target with independently known state | Raw output agrees with known enabled/disabled services; record version and options |
| TOOL-02 | Execute same defined assessment through OpenShield | Execution, exit status, parser output, stored records, asset/run IDs, UI and report agree |
| TOOL-03 | Scanner unreachable; wrong test credential; changed host key; missing tool | Explicit bounded errors, no secret disclosure, no false completion; actual allowed activities only |
| TOOL-04 | Malformed and partial saved output fixtures; duplicate submission | Parser handles supported input or fails clearly; no misleading complete result or unintended duplication |
| TOOL-05 | Repeat baseline assessment three times | Equivalent findings for unchanged known state; reconcile permitted timestamp/run-ID differences |
| FLOW-01 | Approve one remediation, apply to lab target, rerun exact assessment | Defined change observed; positive control proves target still reachable; not merely a timeout |
| FLOW-02 | Produce before/after management report and review with another operator | Each conclusion traces to raw evidence/run/asset; scope and limitations stated; reviewer can explain the result |

Remediation and approval may be manual in the first demo. Label them manual;
do not portray them as implemented application automation. Mocked output and
replayed scans are useful tests but are not live end-to-end execution evidence.

## 6. Evidence record template

For every executed case capture:

```text
Test ID:
Requirement or user task:
Run ID:
Baseline commit SHA:
Deployed source/configuration hashes:
Environment/tool versions:
Timestamp and timezone:
Operator:
Prerequisites and initial state:
Authorized target or fixture:
Steps and exact input:
Expected behavior:
Actual behavior:
Result: PASS / FAIL / BLOCKED / NOT RUN / NOT APPLICABLE
Raw-evidence location and SHA-256:
Screenshot/log reference:
Issue ID, severity, and owner:
Retest revision and run:
Reviewer and acceptance decision:
```

Keep raw evidence immutable once attached to a run. Put only synthetic or
reviewed sanitized artifacts in Git. Store sensitive evidence and videos in
approved access-controlled storage with a retention/deletion decision. Do not
publish host inventories, tokens, patient information, or credentials.

## 7. Baseline report structure

Use the companion observations report and update it with actual results:
objective; tested revision/environment; methodology/scope; test results;
observations/defects; limitations; usability feedback; acceptance decision;
next actions/owners; evidence index.

Record counts of planned, executed, passed, failed, and blocked tests. Do not
present 16 passing unit tests as 100% functional coverage. Record execution
time and operator effort; declare any threshold before evaluating acceptance.

## 8. Team handoff

Patrick owns expected-versus-actual validation and acceptance evidence.
Herbert owns candidate selection, licensing/usage constraints, tool versions
and expected outputs. Anshuman owns API, schema, normalization, orchestration,
and product fixes. Patrick can contribute repairs, but another team member
should review those changes before Patrick's acceptance claim is finalized.

Add CI as a separate engineering task. Automated checks do not replace
human approval or lab acceptance. Previously observed private-repository
ruleset warnings must be resolved or documented as unenforced policy; do not
claim enforced protections without testing them.

## References

[R1] NIST SP 800-115, sections 6-8 and Appendix B:
https://csrc.nist.gov/pubs/sp/800/115/final

[R3] SQLite, Foreign Key Support:
https://sqlite.org/foreignkeys.html
