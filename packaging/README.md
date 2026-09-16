# Original packaging evidence, not deployment instructions

`original/openshield.service.txt` is the unit shipped under `/usr/lib/systemd/system`; `original/openshield-setup.sh.txt` is the setup helper. Content is unchanged, but the files are intentionally non-executable and use `.txt` names. The alternative service is in `../provenance/alternate-openshield.service.txt`. The four RPM transaction scriptlets are in `../provenance/original-audit/rpm_scriptlets.txt`.

The RPM `.spec`, source archive/build pipeline, runtime dependency lock and source commit were not included. Request them. Do not invent an apparently working spec before runtime, dependency, schema and security defects are resolved. The future spec should have a deliberate file allowlist, explicit prerequisites and predictable config/data handling. An `.el9` filename alone is not an EL9 compatibility fix.
