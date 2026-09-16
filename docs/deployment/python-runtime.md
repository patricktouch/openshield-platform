# OpenShield Python Runtime

## Problem

The recovered OpenShield RPM installs Python and pip prerequisites but does not
install the Python packages required by the application.

The packaged systemd unit expects Uvicorn to be available through the system
Python interpreter.

## Test Environment

The runtime was reconstructed on the clean CentOS Stream 10 reproduction VM.

A dedicated virtual environment was created at:

`/opt/openshield/venv`

The original recovered `backend/requirements.txt` was not modified.

## Validation Result

The six recovered application requirements installed successfully into the
virtual environment.

`pip check` returned:

`No broken requirements found.`

Import validation succeeded for:

- FastAPI
- Uvicorn
- Jinja2
- python-multipart
- Paramiko
- Google GenAI

Observed versions included:

- FastAPI 0.141.1
- Uvicorn 0.53.0
- Jinja2 3.1.6
- Paramiko 5.0.0

The complete resolved environment is recorded in:

`backend/requirements.lock.txt`

## Reproducibility Note

`requirements.lock.txt` records exact versions resolved during this test.

It is a resolved dependency snapshot, not yet a cryptographically hash-locked
dependency set. Dependency hashes and supply-chain verification remain future
hardening work.

## Scope Boundary

This change validates Python dependency provisioning only.

It does not validate:

- OpenShield application startup
- database schema completeness
- systemd service configuration
- TLS
- application authentication
- scanner SSH connectivity
- GenAI operation
- Windows agent functionality
