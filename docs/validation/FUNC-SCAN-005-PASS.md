# FUNC-SCAN-005 — Authenticated Nuclei Assessment

**Status:** PASS

## Objective

Validate that OpenShield can execute an authenticated Nuclei assessment
using a configured authentication profile and Nuclei secret file, then
parse and persist the resulting vulnerability finding.

## Environment

- OpenShield Server: 10.0.18.45
- Scanner: kali-scanner01
- Scanner IP: 10.0.18.46
- Target Asset: ansible-vuln-lab
- Target IP: 10.0.18.43
- Profile: Vulnerability - Authenticated Nuclei Assessment
- Nuclei Version: v3.11.1

## Authentication Profile

- Name: FUNC-SCAN-005 ansible-vuln-lab BasicAuth
- Authentication Type: basicauth
- Secret File:
  /etc/openshield/secrets/ansible-vuln-lab-basic.yaml
- Status: Enabled

## Controlled Authentication Condition

The target path:

http://10.0.18.43/.git/config

was protected with HTTP Basic Authentication.

Unauthenticated request:

HTTP 401 Unauthorized

Authenticated request:

HTTP 200 OK

The authenticated response contained the controlled Git configuration:

[core]
    repositoryformatversion = 0
    bare = false
    filemode = true

## Unauthenticated Nuclei Control

The git-config template was executed without a secret file.

Result:

No results found.

This established that the protected resource was not visible to
unauthenticated Nuclei.

## Authenticated Manual Nuclei Validation

Nuclei was executed with:

nuclei \
  -u http://10.0.18.43 \
  -sf /etc/openshield/secrets/ansible-vuln-lab-basic.yaml \
  -t /home/openshield-scan/.local/nuclei-templates/http/exposures/configs/git-config.yaml

Result:

[git-config] [http] [medium] http://10.0.18.43/.git/config

1 match found.

## OpenShield Scan Result

- Scan ID: 7
- Profile: authenticated_vulnerability
- Tool: nuclei
- Status: Completed
- Exit Code: 0

OpenShield executed:

nuclei -u 10.0.18.43 \
  -sf /etc/openshield/secrets/ansible-vuln-lab-basic.yaml \
  -jsonl \
  -severity low,medium,high,critical

## Parsed Finding

- Finding: Git Configuration - Detect
- Severity: medium
- Template ID: git-config
- Matched At: http://10.0.18.43/.git/config

## Raw Scanner Validation

The raw Nuclei output confirmed:

- Secret pre-fetching from authprovider
- HTTP 200 response from the authenticated resource
- template-id: git-config
- severity: medium
- matched-at: http://10.0.18.43/.git/config
- matcher-status: true
- 1 match found

## Functional Validation

- [x] Authentication profile created through OpenShield UI
- [x] Authentication profile associated with correct asset
- [x] Nuclei secret file stored on Kali
- [x] Unauthenticated access returned 401
- [x] Authenticated access returned 200
- [x] Unauthenticated Nuclei produced no finding
- [x] Authenticated Nuclei produced git-config finding
- [x] OpenShield passed secret file with -sf
- [x] Remote Nuclei execution completed
- [x] Exit code 0 returned
- [x] JSONL output retained
- [x] Finding parsed
- [x] Severity preserved
- [x] Template ID preserved
- [x] Matched URL preserved
- [x] Finding persisted in OpenShield UI

## Result

**FUNC-SCAN-005 PASS**

OpenShield successfully performed an authenticated Nuclei assessment
and converted an authentication-dependent scanner result into a
structured vulnerability finding.
