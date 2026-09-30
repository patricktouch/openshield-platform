# FUNC-SCAN-002 — Scan Repeatability

**Status:** PASS

## Objective

Verify that OpenShield can repeatedly execute the same discovery scan
against the same authorized target and consistently execute, parse,
and persist the resulting scanner data.

## Environment

- OpenShield Server: 10.0.18.45
- Scanner: kali-scanner01
- Scanner IP: 10.0.18.46
- Scanner Account: openshield-scan
- Target: Windows-22
- Target IP: 10.0.18.22
- Profile: Discovery - Nmap Top 100 Ports + Service Detection

## Scanner Command

```bash
nmap -sT -sV --top-ports 100 -oX - 10.0.18.22
```


## Test Results

### Three OpenShield scan executions were performed against the same target
Using the same scanner and discovery profile.
#### Scan 1
- Scan ID: 1
- Status: Completed
- Exit Code: 0
- Target: 10.0.18.22
- Port: 3389/tcp
- State: open
- Service: ms-wbt-server
#### Scan 2
- Scan ID: 2
- Status: Completed
- Exit Code: 0
- Target: 10.0.18.22
- Port: 3389/tcp
- State: open
- Service: ms-wbt-server
#### Scan 3
- Scan ID: 3
- Status: Completed
- Started: 2026-09-30 19:09:55
- Completed: 2026-09-30 19:10:09
- Exit Code: 0
- Target: 10.0.18.22
- Port: 3389/tcp
- State: open
- Service: ms-wbt-server