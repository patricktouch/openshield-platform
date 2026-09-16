# CentOS Stream 10 Reproduction

## Hypervisor
- Proxmox VE 9.2
- Node: pve01
- Host CPU: Intel Xeon E3-1225 v3
- Host storage: 1 TB Samsung SSD

## VM
- Name: openshield-lab
- Guest OS: CentOS Stream 10
- CPU: 2 vCPU, type `host`
- RAM: 6 GB
- Disk: 60 GB
- Management IP: 10.0.18.45
- Hostname: openshield-lab.ptouch.lab

## RPM
- Package: `openshield-server-1.0.0-1.el10.noarch`
- SHA-256: `e7ab76cf948961e0fe97207eff2f2276910e0b25473bd70e7a6457562bdb9a83`
- OpenPGP signature: absent

## Installation Result

The RPM installed successfully with:

```bash
sudo dnf install /tmp/openshield.rpm
```

## Installed Paths

Observed installed paths include:

```text
/opt/openshield
/usr/bin/openshield-setup
/usr/lib/systemd/system/openshield.service
```

## Runtime Gap Observed

The installed systemd service attempts to start OpenShield with:

```text
/usr/bin/python3 -m uvicorn main:app --host 0.0.0.0 --port 8443
```

The RPM installs Python and pip prerequisites but does not provision the application Python dependencies or a dedicated virtual environment.

The setup utility was reached during reproduction but was interrupted before configuration was completed.

Runtime remediation will be performed separately after this reproduction record is reviewed and merged.

## Reproduction Boundary

At this stage:

- The RPM integrity was verified before installation.
- The RPM installed successfully on CentOS Stream 10.
- OpenShield application startup has not yet been validated.
- Scanner functionality has not been tested.
- GenAI configuration has not been completed.
- No functional source-code changes have been made.
