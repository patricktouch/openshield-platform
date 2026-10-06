# OpenShield: Baseline Functional Validation and Observations

**Status:** Draft; author and team review required.  
**Prepared by:** Patrick Touch, functional validation lead.  
**Prepared:** September 21, 2026.  
**Evidence period:** User-supplied lab records from September 16-21, 2026.  
**Acceptance scope:** Lab foundation only; not a clinical production release.  
**Baseline commit SHA:** PENDING - record the merged database-schema commit.  
**Deployment run ID:** PENDING - assign before the next baseline test cycle.  
**Reviewers:** PENDING - Herbert for tool scope; Anshuman for backend findings.

## 1. Executive assessment

OpenShield has progressed from a teammate-supplied RPM to a source-controlled
lab implementation with documented runtime reconstruction. Supplied evidence
shows successful service startup, loopback-only listening, successful health
and dashboard requests, and a repaired fresh SQLite initializer that creates
11 application tables. The reported local suite contains 16 passing tests,
including two schema presence/column tests.

These results establish a usable starting point for controlled functional
validation. They do not establish scanner accuracy, end-to-end assessment
completion, safe clinical deployment, database migration correctness, or
healthcare compliance. The next acceptance decision should follow a fixed
baseline test cycle, rather than additional features being added without a
record of current behavior.

**Proposed disposition:** Proceed with isolated lab characterization and a
single-tool integration experiment. Hold production-clinic deployment and
unqualified product/security claims.

## 2. Evidence basis and limits

This draft summarizes supplied screenshots and previously generated static
audit material. No application or scanner was executed by the report drafter.
The current private repository and PR #6 could not be read through the GitHub
connection. The successful schema tests refer to the user's tested working
copy, not a remotely verified merged commit.

Evidence references to attach to the finalized report:

| ID | Evidence already supplied | Interpretation limit |
|---|---|---|
| E01 | RPM SHA-256 and `rpm -Kv`/metadata output | Internal integrity; not publisher authentication |
| E02 | Venv rebuild, `pip check`, import output, dependency-list comparison | Observed package/version reproduction on this VM; not a hash-locked build |
| E03 | Effective systemd command, startup journal, `ss` listener | Runtime configuration and observed listener, not full application authorization |
| E04 | `/health`, dashboard HTTP 200, Windows direct-connect timeout | Reachability in tested paths; timeout alone is not proof of firewall policy |
| E05 | Failing missing-table test followed by two schema tests and 16-test suite passing | SQL/table and column coverage, not all application workflows |
| E06 | Preserved old database, fresh start, 11-table listing, PRAGMA column output | Fresh initialization; upgrade and populated-data integrity not yet demonstrated |
| E07 | Startup smoke test exit status 0, service-stop output | Specific smoke-test checks only |
| E08 | Dashboard screenshot showing 100/100 with zero displayed severity counts | Empty-data score requires review; not a measured security assessment |
| E09 | Submitted team roles, deliverables, and September-December schedule | Planning commitments; not completion evidence |
| A01 | `Vul-Framework_RPM_Static_Audit.md` and recovery records | Original RPM findings; fixes must be rechecked against the selected baseline |

Store reviewed screenshots/logs in approved evidence storage. Add stable
references and SHA-256 values to an evidence manifest. Never manufacture a run
identifier, timestamp, reviewer approval, or command result after the fact.

## 3. Environment and provenance

| Field | Evidence-backed value or outstanding action |
|---|---|
| Hypervisor family | Proxmox VE 9.2; record exact build at the next run |
| Hardware | Xeon E3-1225 v3; 1 TB SSD, according to supplied host records |
| Guest | CentOS Stream 10 |
| Guest sizing | 2 vCPUs with host CPU profile; 6 GiB RAM; 60 GiB virtual disk, per deployment record |
| Python | 3.12.14 observed during runtime validation |
| Application environment | `/opt/openshield/venv` |
| Listener | `127.0.0.1:8443` observed |
| Operator access | SSH local forwarding; not direct LAN application access |
| Original RPM | `openshield-server-1.0.0-1.el10.noarch.rpm` |
| Original RPM SHA-256 | `e7ab76cf948961e0fe97207eff2f2276910e0b25473bd70e7a6457562bdb9a83` |
| Publisher signature | Absent in the supplied RPM |
| Source state | Original recovery preserved in Git history; tested schema repair adds three tables |
| Assessment data | No patient data is required or authorized for this validation plan |
| Source/runtime equivalence | PENDING - record commit SHA and compare deployed files/configuration with that commit |

This is a fresh-environment reconstruction using recovered source, not an
independent clean-room reimplementation. Source authorship, reused components,
and AI-assisted engineering must remain accurately attributed.

## 4. Observations

| Observation | Status | Significance and next check |
|---|---|---|
| RPM installed on CentOS Stream 10 | PASS - observed | Does not establish Stream 9 compatibility |
| Missing Python environment reconstructed | PASS - bounded | Rebuild the complete source-derived deployment, not only pip packages |
| Service uses dedicated venv and non-root identity | PASS - observed configuration | Preserve this in deployment automation |
| Loopback binding with workstation SSH forwarding | PASS - observed | Keep network isolation; application authentication remains separate |
| Health and root dashboard return success | PASS - observed | Exercise every intended demo route with populated and empty data |
| Fresh schema contains 11 application tables | PASS - observed | Validate writes, joins, defaults, repeat initialization, and upgrade behavior |
| Local test suite reports 16/16 passing | PASS - stated suite | Fourteen repository-tool tests plus two schema tests do not establish platform-wide coverage |
| Empty dashboard displays security score 100/100 | REVIEW REQUIRED | Prefer Not assessed/Insufficient data until defined coverage exists |
| Fresh-database migration preserves previous data | NOT RUN | Fresh creation is not an upgrade test |
| Complete scanner -> finding -> remediation -> rescan -> report cycle | NOT RUN | Main product-level evidence still required |
| Independent repeat of full deployment by a teammate | NOT RUN | Needed before calling deployment reproducible end to end |
| Clinical production suitability | NOT ACCEPTED | No authorization, safety, security, or product acceptance established |

## 5. Important limitations to preserve in the report

The three-table change repairs an initialization gap. It is not proof that all
compliance and Windows-report writes, joins, or report views work. Table names
and PRAGMA column output alone do not validate referential integrity or record
relationships. SQLite foreign-key enforcement must be checked on the actual
application connections; declarations by themselves are insufficient [R3].

The original static audit identified absent general management authentication,
weak SSH host-key enrollment/verification, incomplete Windows-agent behavior,
and inconsistent GenAI provider selection. The work shown mitigates direct
network exposure but does not demonstrate those application-level findings
have been resolved. Recheck their current status rather than closing them on
the strength of startup tests [A01].

The existing listener smoke test provides limited checks; harden it separately
to reject unintended IPv6 and secondary listeners, use bounded waits/timeouts,
and avoid conflating a successful root response with functional correctness.

The dashboard screenshot is suitable evidence of UI rendering. It must not be
presented as evidence that a clinic has a security posture of 100/100. A scan
that has not run, has failed, or has partial coverage must remain distinguishable
from a completed scan that found no issues.

## 6. Initial issue register

These are report-local identifiers, not issues created on GitHub. Priorities
and owners are proposals for team approval, not assigned tasks in an external
system.

| ID | Finding or evidence gap | Proposed implementation owner | Patrick's validation |
|---|---|---|---|
| OBS-01 | Unassessed dashboard displays 100/100 | Anshuman | Compare empty, failed, partial, and completed assessment states |
| OBS-02 | No complete tool workflow demonstrated | Anshuman; Herbert selects tool/profile | Known target, raw output, stored records, UI/report consistency |
| OBS-03 | Management authorization not demonstrated | Anshuman | Deny unauthenticated/disallowed actions within an isolated test boundary |
| OBS-04 | SQLite upgrade/round-trip integrity not demonstrated | Anshuman | Disposable populated-data and old-schema tests |
| OBS-05 | Scanner SSH identity checks remain unresolved from audit | Anshuman with Herbert | Reject unknown/changed key; document enrollment |
| OBS-06 | GenAI off-switch/provider behavior remains unresolved | Anshuman | Verify disabled mode produces no outbound provider calls |
| OBS-07 | Windows agent functionality is incomplete in supplied artifact | Anshuman | Demonstrate actual collection/submission or mark out of MVP |
| OBS-08 | Current deployment still derives from original RPM plus reviewed overlays | Anshuman; Patrick verifies | Independent build/deployment from named commit |
| OBS-09 | Independent review and enforced branch rules not verified | Team | Record actual approvals and enforcement limitations |

## 7. Decisions and sign-off

Recommended now: accept this artifact only as a lab foundation for further
characterization. Do not claim all tools validated, production-ready,
HIPAA-compliant, or end-to-end complete.

- Patrick: confirm results and distinguish PASS, FAIL, BLOCKED, NOT RUN.
- Herbert: approve candidate tool, version, usage scope, and constraints.
- Anshuman: review schema assumptions and own platform remediation.
- Team: choose one minimum demonstrable workflow and explicitly defer extras.

Sign-off fields: reviewer, date, accepted scope, open blockers, next decision
date. Leave them blank until the review occurs.

## References

[R3] SQLite, Foreign Key Support, section 2: https://sqlite.org/foreignkeys.html
[A01] Original static RPM audit and recovery files supplied in this conversation.
[E01-E09] User-supplied screenshots and team-planning extracts, as described above.
