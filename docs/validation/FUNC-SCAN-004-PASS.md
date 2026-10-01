# FUNC-SCAN-004 — Credentialed Linux Assessment - SSH

**Status:** PASS

## Objective

Validate that OpenShield can use a dedicated SSH credential profile to
perform a credentialed Linux assessment through the registered Kali
scanner and persist the returned audit data.

## Environment

- OpenShield Server: 10.0.18.45
- Scanner: kali-scanner01
- Scanner IP: 10.0.18.46
- Target Asset: ansible-vuln-lab
- Target IP: 10.0.18.43
- Target OS: Ubuntu 22.04.5 LTS
- Target Account: openshield-audit
- Profile: Credentialed Linux Assessment - SSH

## Credential Configuration

Authentication type:

```text
ssh_key
```
Private key:
```text
/etc/openshield/credentials/ansible-vuln-lab_ed25519
```

Credential profile:
```text
FUNC-SCAN-004 ansible-vuln-lab
```
#### The credential profile was associated with asset ID 2.

## SSH Validation
Noninteractive SSH was validated manually from kali-scanner01 using:
```bash
ssh \
  -i /etc/openshield/credentials/ansible-vuln-lab_ed25519 \
  -o IdentitiesOnly=yes \
  -o BatchMode=yes \
  -o ConnectTimeout=10 \
  openshield-audit@10.0.18.43 \
  hostname
```
### Result:
```bash
ansible
```

The target SSH host key was independently verified before being added to
the openshield-scan account's known_hosts file.
## OpenShield Scan
- Scan ID: 6
- Profile: credentialed_linux
- Tool: ssh-credentialed-audit
- Status: Completed
- Exit Code: 0
## Audit Data Collected
The raw scanner output included:
- Hostname
- Operating system information
- Kernel information
- Listening network ports
- Running services
- Installed packages
- Security update assessment

#### Examples:
```text
=== HOSTNAME ===
ansible

=== OS ===
Ubuntu 22.04.5 LTS

=== KERNEL ===
Linux ansible 6.8.0-138-generic
```

# Findings Behavior
No vulnerability finding was created.
At scan time the target returned no matching Ubuntu security-update
entries from:

```bash
apt-get -s upgrade 2>/dev/null | grep '^Inst' | grep -i security
```

This is expected behavior. OpenShield only creates the normalized
ubuntu-pending-security-updates finding when matching security-update
lines are present.
Functional Validation
- [x] Authorized Linux target selected
- [x] Dedicated credential profile selected
- [x] SSH-key authentication used
- [x] Target host key verified
- [x] Noninteractive SSH succeeded
- [x] Credentialed assessment executed remotely
- [x] Exit code 0 returned
- [x] Hostname collected
- [x] OS information collected
- [x] Kernel information collected
- [x] Listening ports collected
- [x] Running services collected
- [x] Installed packages collected
- [x] Raw scanner output persisted
- [x] Empty security-update result handled without failure
- [x] Scan persisted as Completed
Implementation Observation
The recovered source contains runtime support for credential profiles,
but no credential-profile provisioning workflow was identified.
For FUNC-SCAN-004, the credential profile was manually provisioned in
the OpenShield SQLite database and the SSH credential was manually
provisioned on kali-scanner01.
This should be tracked separately as a credential-management
configuration/product requirement and does not affect the successful
credentialed scan execution validated by this test.


# Result
### FUNC-SCAN-004 PASS
OpenShield successfully performed a credentialed Linux assessment using
a dedicated SSH key through kali-scanner01 and persisted the resulting
Linux audit output.

