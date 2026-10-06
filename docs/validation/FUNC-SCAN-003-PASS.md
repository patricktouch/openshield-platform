# FUNC-SCAN-003 — Nuclei Vulnerability Assessment

**Status:** PASS

## Objective

Validate that OpenShield can remotely execute a Nuclei vulnerability
assessment, receive JSONL scanner output, parse a vulnerability finding,
and persist the structured result.

## Environment

- OpenShield Server: 10.0.18.45
- Scanner: kali-scanner01
- Scanner IP: 10.0.18.46
- Scanner Account: openshield-scan
- Target Asset: ansible-vuln-lab
- Target IP: 10.0.18.43
- Nuclei Version: v3.11.1
- Nuclei Templates: v10.4.9

## OpenShield Profile

Vulnerability - Nuclei Security Assessment

## OpenShield Command

```bash
nuclei -u 10.0.18.43 -jsonl -severity low,medium,high,critical
```
Functional Validation
- [x] Authorized target reachable from scanner
- [x] openshield-scan account can execute Nuclei
- [x] Nuclei templates available
- [x] Known positive condition independently verified
- [x] OpenShield remotely executed Nuclei
- [x] Nuclei returned exit code 0
- [x] JSONL scanner output retained
- [x] Vulnerability finding parsed
- [x] Severity preserved
- [x] Template ID preserved
- [x] Matched URL preserved
- [x] Finding displayed in OpenShield UI
Observations
1. Missing-security-header results discovered during preliminary testing
   were informational severity and therefore correctly excluded by the
   OpenShield profile's low,medium,high,critical severity filter.
2. The Nuclei directory-listing template was excluded by Nuclei's default
   ignore policy and was not used as the final positive control.
3. ANSI terminal escape sequences are visible in portions of the raw
   scanner output. This is a presentation issue and did not affect
   scanner execution, JSONL parsing, or finding persistence.
4. No discovered services are associated with this scan, which is
   expected because this profile produces vulnerability findings rather
   than Nmap service-discovery records.

### Notes
- Location of all of Nuclei Template
- https://github.com/projectdiscovery/nuclei-templates/tree/main/http/exposures/configs