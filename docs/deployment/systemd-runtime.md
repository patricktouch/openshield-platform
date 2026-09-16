# OpenShield systemd Runtime Override

## Problem

The recovered RPM installs a systemd service that starts OpenShield with:

```text
/usr/bin/python3 -m uvicorn main:app --host 0.0.0.0 --port 8443

```

This has two problems:

1. It does not use the validated OpenShield virtual environment.
2. It binds the management application to every IPv4 interface.

## Remediation

The lab deployment uses a systemd drop-in:

`packaging/systemd/10-runtime.conf`

The resulting runtime command is:

```text
/opt/openshield/venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8443
```

This keeps OpenShield on VM loopback while application authentication and TLS
remain unresolved.

## Scope

## Validation Result

The override was installed on the CentOS Stream 10 reproduction VM and
recognized by systemd.

The effective service configuration used:

```text
/opt/openshield/venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8443
```

Observed runtime properties:

- service user: `openshield`
- service group: `openshield`
- working directory: `/opt/openshield/backend`
- listener: `127.0.0.1:8443`
- `/health` returned HTTP 200
- `/health` response: `{"status":"healthy"}`
- service remained disabled for automatic boot
- dashboard root returned HTTP 200
- direct access to `10.0.18.45:8443` failed as expected because the service is loopback-only

The service was not exposed on `0.0.0.0`.

## Scope Boundary

This change validates the Python runtime integration and controlled systemd
startup.

It does not yet validate:

- database schema completeness
- scanner connectivity
- TLS
- management authentication
- GenAI functionality
- Windows agent functionality
