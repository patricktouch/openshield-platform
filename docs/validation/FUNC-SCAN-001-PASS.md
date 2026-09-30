# FUNC-SCAN-001 - PASS

## Test Objective

Validate the end-to-end OpenShield discovery workflow:

OpenShield → Kali Scanner → Nmap → Authorized Target → Parser → Database → UI

## Test Environment

- OpenShield Server: `10.0.18.45`
- Kali Scanner: `kali-scanner01` — `10.0.18.46`
- Scanner Account: `openshield-scan`
- Authorized Target: `Windows-22` — `10.0.18.22`
- Scan Profile: `Discovery - Nmap Top 100 Ports + Service Detection`
- Authentication Profile: `None`
- Credential Profile: `None`

## Expected Result

OpenShield should:

1. Execute the selected Nmap discovery profile through the registered Kali scanner.
2. Successfully reach the authorized target.
3. Record the scan lifecycle.
4. Parse discovered services from the Nmap output.
5. Store the results in the OpenShield database.
6. Display the scan and discovered services in the web interface.
7. Preserve the results after an OpenShield service restart.

## Observed Result

The assessment completed successfully.

OpenShield executed:

```text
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

