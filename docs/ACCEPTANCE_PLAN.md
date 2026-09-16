# Professor-facing acceptance plan

## Gate A: source recovery (evidence produced here)

Show the original package hash, selected file mapping, excluded-file manifest, unchanged-file verification, source walkthrough and known defects. Explain that this gate did not execute the application. Record who confirmed the author/source choice and who reviewed the import.

## Gate B: reproducible startup (not performed)

In a disposable CentOS Stream 9 lab, record exact OS, runtime, source commit, resolved dependency lock and intended schema. Starting from an empty environment must create the required schema and start as an unprivileged service without undocumented files copied from an old VM. Restart must preserve expected test data. Use synthetic fixtures and mock cloud/SSH dependencies first. Establish authentication/private ingress before connecting a live scanner.

## Gate C: one complete authorized assessment (not performed)

Choose one owned or explicitly authorized lab target and record written scope. Demonstrate discovery/assessment, a persisted raw result, normalized findings, a chosen remediation, a genuine rescan and a management report showing verified change. Correlate all evidence with one run ID and exact code/artifact version. Include a failure case: unreachable scanner, malformed tool output, revoked authentication, or a changed SSH host key.

## Gate D: packaging and handover (not performed)

Build an allowlisted EL9 RPM from a reviewed commit in a clean builder, inspect it, sign it with a team key, and record its SHA-256. Test fresh installation, upgrade, restart, uninstall/data-retention behavior and SELinux-enforcing operation on disposable VMs. Show which steps are automated and which are manual. Do not claim bit-for-bit reproducible builds without a repeated-build comparison.

## Minimum submission evidence

| Claim | Evidence needed |
|---|---|
| This is the team's reviewed source | Commit, pull request, author, independent reviewer, provenance |
| A clean environment can run it | OS/runtime/lock inventory and clean-start transcript |
| The assessment pipeline works | Authorized target, before/after run IDs and persisted evidence |
| The system is safer than the recovered state | Tests tied to closed security defects |
| The team contributed something original | Explicit contribution statement and evaluation, distinct from upstream tools |
| Known limitations are understood | Open-issue list and unsupported/disabled feature labels |

Repository cleanliness alone does not prove those claims. A screenshot of a dashboard is not an end-to-end acceptance result. The professor's exact grading rubric was not supplied; align this plan with that rubric before submission.

## Proposed fix order

Confirm authorship/architecture and freeze the import. Establish an explicit runtime and dependency lock. Complete the schema and remove import-time side-effect coupling. Add authentication/private ingress and scanner identity controls. Prove one end-to-end path. Refactor only after characterization tests. Repackage last. Optional GenAI and the Windows agent should not block the core path unless they are required by the approved scope; accurately disable or defer incomplete claims.
