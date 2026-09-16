# A small-team Git workflow

## One source of truth

Repository -> reviewed pull request -> tested commit -> built artifact -> deployment.

The RPM is an output of that flow, not a replacement for the repository. Servers run released code; they should not become the only copy of source changes. Large VM images and original RPM evidence belong in restricted artifact storage with checksums, not the source tree.

## First recovery change

Use `recovery/openshield-rpm-import` for unchanged source plus provenance and recovery tooling. Do not mix in dependency upgrades, feature changes or formatting. Review the files, run the static checks, merge when the recovery evidence is accepted, then tag the exact imported commit `openshield-recovered-1.0.0` with an annotation that it is NOT deployment-ready. No release artifact is approved by this tag.

## Everyday change

Start from an updated main branch, create one small branch such as `fix/openshield-db-schema`, make a focused change, run its tests, push your branch and open a pull request. Another member reviews the diff, behavior and evidence before merge. Link the issue/backlog ID and acceptance result. Use personal GitHub identities; do not share a Git identity or a signing key. GitHub's documented lightweight workflow follows this branch/change/review/merge model [R1].

For a small capstone, avoid adding a permanent develop branch or complex GitFlow before it solves a real problem. Suggested prefixes: `fix/`, `feature/`, `docs/`, `test/` and this one-time `recovery/`.

## Main-branch rules

Require pull requests, at least one independent review, passing relevant checks and resolved review comments. Disallow force-pushes and direct routine edits to main. Availability/enforcement for private repositories depends on the GitHub plan; do not assume that a CODEOWNERS file alone enforces review. Confirm actual settings in GitHub. Where technical protection is unavailable, document the limitation and still use reviewed pull requests; do not label a convention as an enforced control [R2].

Patrick can coordinate integration, but Patrick's own changes also need review. Do not make Patrick the sole mandatory reviewer in a way that prevents review of Patrick's own pull requests. Name a second team reviewer before enforcing the rule.

## CI boundary

The new `openshield-static.yml` workflow uses a GitHub-hosted runner, read-only repository permission, no project secrets, no deployment, and a commit-pinned checkout action with credential persistence disabled. It runs only the newly written inspection tools and their tests. It does not install requirements or execute recovered application code. SHA pinning and minimal workflow permissions follow GitHub's security guidance [R3].

That does not sandbox arbitrary future edits to the validator/test/workflow files. Review those as executable CI code. Do not attach this recovery job to a scanner VM or other privileged self-hosted runner. GitHub runners are not a test of CentOS compatibility.

See [references](REFERENCES.md) for R1-R3. Root CI files already in the repository are not replaced by this import.
