# Recovery provenance

Original RPM SHA-256:

```text
e7ab76cf948961e0fe97207eff2f2276910e0b25473bd70e7a6457562bdb9a83
```

The original upload is the source of this recovery, not a verified source-code repository or a trusted publisher signature. The package is unsigned. Matching digests identify bytes; they do not authenticate the author's identity.

`import-manifest.json` maps each recovered repository file to its exact installed RPM path, original SHA-256 and size. Every selected file's content is unchanged. The service/helper filenames were changed to `.txt` deliberately; this rename does not alter file bytes. Execute permissions were removed and no package symlinks were created. `backend/static/.gitkeep` is an explicitly new placeholder to retain the original empty static directory in Git.

`excluded-files.json` identifies all 51 backup/development candidates left out of the active source tree. They were not deleted from the original RPM. Do not infer the newest working version from a name such as `main_clean.py`; `main.py` is selected because the installed systemd unit loads `main:app`. The installed unit in `/usr/lib/systemd/system` is the operational evidence; the second unit is preserved separately as a conflicting artifact.

`source-map.json` records function ranges, routes and schema declarations at the import snapshot. Later code changes can make those line numbers stale. Preserve this file as historical evidence and generate a separately labeled current map if needed.

`original-audit/` includes selected records from the prior static audit. The complete audit report and evidence ZIP are registered by hash in `artifact-register.json` and should be retained outside Git. Native `rpmkeys`, DNF resolution, package installation and live CentOS tests were not performed. No RPM content was imported or executed as code.

## Missing provenance to request

Record the teammate's name/handle, actual source directory or source archive, RPM `.spec`, exact OS and Python versions, dependency inventory, sanitized schema/migrations, external tool versions, source origins/licenses, and a working-demo description. No API key, password, SSH private key, live database or real target records are requested.

Git history begins at recovery. Do not manufacture historical commits or attribute the original implementation to the person importing it. Record import work and original implementation as different contributions.
