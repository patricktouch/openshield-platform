# Reference register

Retrieved for the recovery preparation. External documentation is a reference for proposals, not evidence of completed runtime tests.

- R1: GitHub, GitHub flow: https://docs.github.com/en/get-started/using-github/github-flow
- R2: GitHub, About protected branches (including private-repository plan limitations): https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- R3: GitHub, Secure use reference: https://docs.github.com/en/actions/reference/security/secure-use
- R4: Red Hat, Installing and using Python on RHEL 9 (EL9 runtime guidance; CentOS-specific validation remains required): https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/9/html/installing_and_using_dynamic_programming_languages/assembly_installing-and-using-python_installing-and-using-dynamic-programming-languages
- R5: Checkout v4.2.2 immutable commit, verified from the official action repository: https://api.github.com/repos/actions/checkout/git/ref/tags/v4.2.2 ; commit `11bd71901bbe5b1630ceea73d27597364c9af683`. This is a deliberately pinned version, not a claim of being the newest release. The runner and its preinstalled Python are not thereby bit-for-bit pinned.
- P1: Existing project README read through the connected GitHub account: https://github.com/patricktouch/Vul-Framework/blob/main/README.md
- P2: Existing academic integrity policy: https://github.com/patricktouch/Vul-Framework/blob/main/ACADEMIC_INTEGRITY.md
- P3: Existing validation workflow and policy script: `.github/workflows/validate.yml`, `tools/validate-repo.sh` in that repository. These were inspected, not modified.

The application observations are grounded in the actual uploaded RPM, `provenance/import-manifest.json`, `provenance/source-map.json` and the prior audit records. References to repository main describe what was read during preparation, not a guarantee that it has not changed since then.
