# OpenShield validation timeline and ownership

**Prepared:** September 21, 2026.  
**Status:** Proposed operating plan mapped to the supplied team expectations.  
**Final submission date:** PENDING - the provided schedule says December 1-Final.

## 1. Ownership boundaries

| Person | Primary responsibility supplied by the team | Practical output |
|---|---|---|
| Herbert | Tool evaluation and selection | Candidate matrix, fit/constraints, deployment/licensing notes, proposed profile and expected output |
| Patrick | Tool functionality and validation | Test cases, measured results, defects/limitations, acceptance recommendation and evidence report |
| Anshuman | Backend and platform integration | APIs, data persistence, result normalization, orchestration, policy/approval behavior and platform fixes |
| Team | Integrated MVP, risks/issues, final presentation | Agreed scope, end-to-end evidence, decision register and demonstration |

Patrick's source recovery, repository setup and runtime/schema testing are
supporting engineering contributions. They should not silently transfer all
backend delivery responsibility to Patrick. Record actual authorship and
assign backend fixes to the backend owner, with agreed support.

## 2. Immediate week: September 21-27

| Day/window | Patrick's planned activity | Required output/dependency |
|---|---|---|
| Sep 21 | Confirm schema PR review/merge; freeze and identify tested baseline | Named SHA, deployment differences, rollback checkpoint, source/evidence references |
| Sep 22 | Execute startup, ingress, empty-state and non-executing UI tests | First baseline result log; score semantics issue if reproduced |
| Sep 23 | Test synthetic asset validation and restart persistence | Expected/actual evidence; actionable defects assigned |
| Sep 24 | Exercise disposable schema/upgrade/restore checks; review write/read test plan with Anshuman | Clear limits of schema repair; preserved data; backend issues |
| Sep 25 | Complete report v0.1; meet with Herbert and Anshuman | Agree one tool/profile, one target and evaluation criteria; sign off next scope |
| Sep 26-27 | Buffer, review, targeted retest or isolated-target preparation | No silent scope expansion; all incomplete cases marked BLOCKED/NOT RUN |

Dates are proposed work slots, not promises of availability or claimed
completion. If one activity blocks, record the blocker and owner rather than
compressing the safety review.

## 3. Milestone plan aligned to the supplied schedule

| Period | Patrick: validation/evidence | Herbert and Anshuman dependency | Team exit criterion |
|---|---|---|---|
| Sep 21-27 | Baseline report v0.1; functional cases; defect register | Herbert: candidate/profile; Anshuman: schema/route review and stable baseline | Tool list and test criteria agreed; current baseline claims bounded |
| Sep 28-Oct 4 | Execute one tool against known target; compare raw and platform results | Herbert: version and expected behavior; Anshuman: adapter, persistence and normalization | At least one tool validated through intended integration |
| Oct 5-11 | Regression, repeatability and bounded failure tests | Herbert: review weak/failed options; Anshuman: execution/dependency handling | Assessment workflow repeatable with documented failure behavior |
| Oct 12-18 | Error handling, input/output fidelity and MVP scope review | Herbert: confirm MVP toolset; Anshuman: findings/compliance/context integration | Narrow tool chain stable; unsupported features explicitly excluded |
| Oct 19-Nov 1 | Scenario validation and lab dry-run recording | Anshuman: Discover/Assess/Prioritize and approval boundaries; Herbert: tuning/docs | Core lifecycle demonstrated; clinic-demo go/no-go by Nov 1 is proposed |
| Nov 2-15 | Full acceptance run; management-report comprehension; approved clinic-stakeholder sandbox demo/video | Anshuman: Verify/Report; team/clinic: approvals and participant availability | End-to-end MVP acceptance on defined lab scenario; clinic session optional |
| Nov 16-30 | Evidence consolidation, known limitations, repeat deployment/restore tests | Anshuman: package/backup/operations; Herbert: tool decisions and limits | Release candidate with repeatable deployment and rollback instructions |
| Dec 1-Final | Final regression, frozen evidence, timed rehearsal and submission review | Team: final hardening/reset and presentation | Final demonstration and submission ready; exact due date confirmed |

## 4. Demo decision and fallback

A clinic setting is an optional stakeholder-validation opportunity, not a
prerequisite for an end-to-end technical demonstration. Do not make the final
grade depend on clinic network access or recording approval.

By the proposed Nov 1 gate, demonstrate the defined workflow in the isolated
lab. If it fails, narrow the scope and continue technical validation rather
than scheduling a production pilot. If permissions are delayed but technical
acceptance passes, record the same end-to-end lab scenario with a clinic-like
use case and clearly label it simulated. Obtain stakeholder report feedback
separately when approved.

## 5. Weekly working rhythm

At the start of each week, agree one testable outcome and owner. Midweek,
record failures and owner-specific blockers. End the week with Patrick's
expected-versus-actual review, Herbert's tool decisions, and Anshuman's fix
status. Update an issue register and the next milestone decision.

Each accepted defect fix needs a linked test, evidence, human review and
retest revision. The main branch should not accumulate unrelated repairs in a
single validation PR. Documentation of a manual approval is not proof of an
implemented approval API.

## 6. Planning measures

Track executed/failed/blocked tests, critical-path completion, run duration,
operator effort, fixture agreement, repeat-run consistency, and report
comprehension. State limitations of the sample. Proposed demo requirement:
three consecutive complete runs with no unexplained failures or undeclared
manual interventions, including an independently followed run by a teammate.
This threshold is a project acceptance proposal, not a published standard.
