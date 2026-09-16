# OpenShield Recovery Import

This folder is laid out to copy directly into the root of the `openshield-platform` repository while on the `recovery/openshield-rpm-import` branch.

It contains source and evidence recovered from the analyzed RPM. It intentionally does not include the RPM binary itself, secrets, a live database, API keys, or VM images.

## Expected destination

Copy the contents of this folder into:

`C:\Users\ptouch\Desktop\openshield-platform`

After copying, `backend/main.py` should exist directly under the repository root as:

`openshield-platform/backend/main.py`

## Verification after copy

From Git Bash in the repository:

```bash
git status
ls -lh backend/main.py
wc -l backend/main.py
```

The recovered `backend/main.py` should be 4,501 lines.

Then stage and inspect before committing:

```bash
git add .
git diff --cached --stat
git diff --cached --name-status
```
