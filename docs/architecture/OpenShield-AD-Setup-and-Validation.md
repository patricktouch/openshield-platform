# OpenShield Active Directory Environment - Proxmox Pivot Update

**Project:** OpenShield Capstone  
**Branch:** `infra/ad-environment`  
**Environment:** Proxmox VE lab  
**Domain:** `openshield.net`  
**Current Phase:** Active Directory infrastructure build and validation  
**Status:** Completed

---

## 1. Purpose

The OpenShield capstone has moved beyond isolated scanner validation and is now being expanded into a more realistic small-business environment.

The immediate objective is to build a functioning Active Directory environment that can later be assessed by OpenShield. The environment should represent an organization with limited cybersecurity resources but with real identity infrastructure, domain-joined endpoints, servers, authentication services, and normal network dependencies.

The original plan was to use `10.0.18.2` as the Active Directory server. Preflight validation revealed that `10.0.18.2` is an active Hyper-V host and should not also become the domain controller.

The design was therefore revised to deploy a dedicated Windows Server VM on Proxmox.

---

## 2. Architecture Pivot

### Original plan

```text
10.0.18.2
Windows Server
Active Directory / DNS
openshield.net
```

### Preflight finding

The system at `10.0.18.2` was identified as:

```text
Hostname: Pat-HyperV
Role: Active Hyper-V host
IP: 10.0.18.2
```

Installed components included Hyper-V, Hyper-V management tools, Hyper-V PowerShell, file/storage services, Windows Defender, and RSAT components.

Active VM inventory included systems such as GNS3 VM, Windows 10-SAFEEXE, Kali Linux, RHEL, Ubuntu, and Windows sandbox/test systems.

### Decision

 **NOT** promoting `Pat-HyperV` to a domain controller.

Instead:

```text
Pat-HyperV
10.0.18.2
Role: Hyper-V host only
```

Create a dedicated domain controller VM on Proxmox:

```text
OS-DC01
10.0.18.3
Windows Server 2022 Standard Evaluation
Future roles:
  - Active Directory Domain Services
  - DNS
```

This gives the capstone better separation of duties, cleaner failure isolation, and a more realistic architecture.

---

## 3. Environment

| System | Role |  IP Address | Status |
|---|---|------------:|---|
| Pat-HyperV | Existing Hyper-V host | `10.0.18.2` | Existing infrastructure
| Windows Server | Planned AD DS / DNS domain controller |   `10.0.18.3` | Preflight in progress |
| Windows-22 | Windows domain endpoint |   `10.0.18.47` | Online; ICMP blocked by Windows Defender Firewall |
| ansible-vuln-lab | Ubuntu target |  `10.0.18.43` | Existing lab target |
| OpenShield | OpenShield application server |  `10.0.18.45` | Reachable |
| kali-scanner01 | OpenShield scanner |  `10.0.18.46` | Reachable |
| Proxmox | Hypervisor |  `10.0.18.44` | Existing infrastructure |
| Default gateway | Network gateway |   `10.0.18.1` | Reachable |


Network:

```text
Subnet:   10.0.18.0/24
Gateway:  10.0.18.1
```

Planned AD namespace:

```text
openshield.net
```

---

## 4. Proxmox Domain Controller VM

### VM identity

```text
Proxmox VM ID: 103
VM Name:       OS-DC01
Hypervisor:    pve01
```

### Windows installation

Installed:

```text
Windows Server 2022 Standard Evaluation
Desktop Experience
Build: 20348
```

### VM configuration

```text
Machine:          q35
Firmware:         OVMF (UEFI)
EFI Disk:         Enabled
SCSI Controller:  VirtIO SCSI single
QEMU Agent:       Enabled
TPM:              Not required

Disk Bus:         SCSI
Disk Size:        60 GiB
Storage:          local-lvm
Discard:          Enabled

Sockets:          1
Cores:            2
CPU Type:         host

RAM:              4096 MiB
Ballooning:       Disabled

Bridge:           vmbr0
NIC Model:        VirtIO
VLAN:             None
```

---

## 5. VirtIO Driver Installation

Windows Server initially required VirtIO drivers to recognize Proxmox virtual hardware.

### Storage driver

During Windows Setup:

```text
Load driver
-> VirtIO CD
-> vioscsi
-> 2k22
-> amd64
```

The VirtIO SCSI driver allowed Windows Setup to detect the VM disk.

### Network driver

After installation:

```text
NetKVM
-> 2k22
-> amd64
```

Validated network adapter:

```text
InterfaceDescription: Red Hat VirtIO Ethernet Adapter
Status:               Up
LinkSpeed:            10 Gbps
```

---

## 6. Initial DC Preflight

Initial Windows-generated hostname:

```text
WIN-SOLDU3A8U1K
```

Initial DHCP configuration:

```text
IPv4:      10.0.18.239
Prefix:    /24
Gateway:   10.0.18.1
DNS:       10.0.18.1
Address:   DHCP
```

Windows version:

```text
WindowsProductName: Windows Server 2022 Standard Evaluation
WindowsVersion:     2009
OsBuildNumber:      20348
```

Time validation:

```text
Time zone: Pacific Time
Windows Time service: synchronized
Source: time.windows.com
```

Result:

```text
AD-PREFLIGHT-002
PASS
```

---

## 7. Static Network Configuration

The new DC was assigned:

```text
IPv4 Address: 10.0.18.3
Prefix:       /24
Gateway:      10.0.18.1
DNS:          10.0.18.1
```

The DNS setting is temporary until AD DS and DNS Server are installed.

Validated connectivity:

```text
10.0.18.1   Gateway        PASS
10.0.18.45  OpenShield     PASS
10.0.18.46  Kali scanner   PASS
```

External DNS resolution was validated with:

```powershell
Resolve-DnsName microsoft.com
```

Result:

```text
AD-PREFLIGHT-003
Static Network Configuration
PASS
```

---

## 8. Hostname Configuration

The generated hostname was renamed:

```text
WIN-SOLDU3A8U1K
        ->
OS-DC01
```

Command:

```powershell
Rename-Computer -NewName "OS-DC01" -Restart
```

After reboot:

```text
Hostname:     OS-DC01
IPv4:        10.0.18.3
Gateway:     10.0.18.1
DNS:         10.0.18.1
External DNS resolution: PASS
```

Result:

```text
AD-PREFLIGHT-004
Final DC Pre-Promotion Baseline
PASS
```

---

## 9. Current State

```text
OS-DC01
Windows Server 2022 Standard Evaluation
10.0.18.3/24
Gateway: 10.0.18.1
Temporary DNS: 10.0.18.1
VirtIO NIC: Operational
RDP: Enabled
Time synchronization: Working
LAN connectivity: Working
External DNS resolution: Working
```

The system has **not yet been promoted to a domain controller**.

The `openshield.net` forest has **not yet been created**.

---

## 10. Next Phase - AD DS Role Installation

Next action:

```powershell
Install-WindowsFeature AD-Domain-Services -IncludeManagementTools
```

Validation:

```powershell
Get-WindowsFeature AD-Domain-Services
```

Expected:

```text
Active Directory Domain Services
Installed
```

Also verify:

```powershell
Get-Module -ListAvailable ActiveDirectory
```

Do not promote the server until the role installation is verified.

---

## 11. Planned Forest Promotion

After AD DS role validation:

```text
Server: OS-DC01
IP:     10.0.18.3
Forest: openshield.net
```

After promotion, change the DNS client from:

```text
10.0.18.1
```

to:

```text
10.0.18.3
```

The DNS Server role will then resolve the local AD namespace and use upstream DNS forwarders for Internet resolution.

---

## 12. Planned Active Directory Structure

```text
openshield.net
|
+-- Users
|   +-- Employees
|   +-- Administrators
|
+-- Computers
|   +-- Workstations
|   +-- Servers
|
+-- Groups
    +-- Employees
    +-- IT-Admins
```

Minimum validation targets:

- One normal domain user
- One administrative user
- One security group
- One domain-joined Windows endpoint

---

## 13. Planned Windows Endpoint Integration

Target:

```text
Windows-22
10.0.18.47
```

Before domain join:

```text
Preferred DNS: 10.0.18.3
```

Then join:

```text
openshield.net
```

Validation will include:

- Domain discovery
- Domain join
- Domain-user authentication
- DNS
- Kerberos
- LDAP
- SMB
- RDP
- Group membership
- Basic Group Policy behavior

Note: Windows-22 currently blocks ICMP ping using Windows Defender Firewall. This is not considered an AD failure by itself.

---

## 14. Future OpenShield Assessment Direction

After the AD environment is stable, OpenShield can begin assessing identity infrastructure.

Potential future areas include:

- Domain controller discovery
- LDAP / LDAPS exposure
- Kerberos discovery
- SMB exposure
- DNS discovery
- RDP exposure
- AD-related service exposure
- TLS configuration
- Credentialed Windows assessment
- Local and domain administrative privileges
- Account and group configuration
- Password policy visibility
- Stale or risky accounts
- Privileged group membership
- Windows Defender state
- Windows Firewall state
- Security update status

These capabilities should not be implemented until the AD baseline is complete.

---

## 15. BloodHound Direction

A later project goal is to integrate BloodHound-derived Active Directory relationships into OpenShield Maps.

Potential visualization goals:

- Complex AD attack paths
- Nested and hidden group relationships
- Privileged account relationships
- Misconfigured ACLs
- Delegation relationships
- Shortest path to Domain Admin

This will be evaluated only after the domain is functioning and basic identity assessment is validated.

---

## 16. Git Workflow

Current branch:

```text
infra/ad-environment
```

This branch should contain:

```text
docs/architecture/
AD architecture documentation
AD validation documentation
network diagrams
test evidence
```

Personal notes remain excluded:

```gitignore
docs/personal_notes/
```

Recommended flow:

```text
main
 |
 +-- completed scanner baseline
 |
 +-- infra/ad-environment
      |
      +-- Proxmox DC build
      +-- AD DS
      +-- DNS
      +-- openshield.net
      +-- domain join
      +-- AD validation
```

After AD validation, merge this branch and create a separate branch for OpenShield AD assessment or BloodHound integration.

---

## 17. Validation Log

| Validation ID | Description | Result |
|---|---|---|
| AD-PREFLIGHT-001 | Evaluate `10.0.18.2` as DC candidate | **FAIL as DC candidate** - active Hyper-V host |
| AD-PREFLIGHT-002 | New Proxmox Windows Server baseline | **PASS** |
| AD-PREFLIGHT-003 | Static `10.0.18.3` network configuration | **PASS** |
| AD-PREFLIGHT-004 | Final hostname/network pre-promotion baseline | **PASS** |
| AD-ROLE-001 | Install AD DS role | **PASS** |
| AD-FOREST-001 | Create `openshield.net` forest | **PASS** |
| AD-DNS-001 | Validate AD-integrated DNS | **PASS** |
| AD-STRUCT-001 | Create OU/user/group structure | **PASS** |
| AD-JOIN-001 | Join Windows-22 to domain | **PASS** |
| AD-AUTH-001 | Validate domain authentication | **PASS** |
| AD-SVC-001 | Validate DNS/Kerberos/LDAP/SMB | **PASS**|

---

## 18. Current Stop Point

```text
OS-DC01
10.0.18.3
Windows Server 2022 Standard Evaluation
Hostname configured
Static IP configured
Gateway configured
Temporary DNS configured
RDP working
LAN connectivity working
External DNS working
AD DS not yet installed
Forest not yet created
```

### Next command

```powershell
Install-WindowsFeature AD-Domain-Services -IncludeManagementTools
```

Stop after installation and validate the role before forest promotion.

---

## 19. Capstone Summary

This architecture strengthens the capstone by moving OpenShield from scanning isolated vulnerable hosts to assessing the infrastructure of a functioning small organization.

The final environment will include:

```text
Identity
Active Directory
DNS
Domain-joined Windows endpoints
Linux servers
Network services
Authentication
Vulnerability assessment
Credentialed assessment
Attack-path visualization
```

This supports the project's cybersecurity-poverty-line focus by showing how OpenShield can provide practical security visibility across a realistic small-business environment.
