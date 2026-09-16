# Draft decision: OpenShield recovery alongside the existing baseline

Status: PROPOSED; not an approved team decision.

## Context

The existing `patricktouch/Vul-Framework` README describes Faraday Community as a benchmark/integration substrate and separately attributes team work. The recovered RPM supplies a standalone FastAPI/SQLite/Paramiko application. Importing source is not a decision that those two architectures are equivalent.

## Proposed immediate decision

Preserve existing deployment files and project history. Add the recovered application under `components/openshield/` on `recovery/openshield-rpm-import`. Label it recovered/unvalidated. Keep the current repo name and remote during recovery; a rename is not needed to establish source control. The product can be called OpenShield while the capstone repository retains its existing name.

## Decision required before a deployment demo

The team must choose and record whether OpenShield replaces the Faraday experiment, is compared against it, or adds a clearly defined component to it. Name the actual baseline used in the demo. Update the root README, architecture records, acceptance tests and original-contribution statement together. Do not present unimplemented integration as complete.

## Why not install first?

Installing the RPM changes a host and starts from a derived artifact. Source recovery and review can proceed without CentOS, root access or a Gemini key. A later disposable CentOS Stream 9 VM is a validation environment, not the only source of truth.

## Next accountable decisions

Confirm original code authorship and source terms, explicit Python target, dependency-resolution approach, schema/migrations, private ingress/authentication, scanner toolchain, and the minimum defensible demo. Record each decision and result; do not infer them from the setup menu.
