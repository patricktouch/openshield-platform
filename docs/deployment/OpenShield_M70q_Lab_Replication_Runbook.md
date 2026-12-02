# OpenShield Pilot Lab Setup Runbook
## Lenovo ThinkCentre M70q: Proxmox + CentOS Stream 10 + Kali Linux

> **Status: Draft for team-assisted pilot deployments.**
>
> This runbook documents the OpenShield reference lab environment.
> Pilot setup and assessments are coordinated with the OpenShield team.
> Some deployment steps require direct team assistance.
>
> To discuss a pilot, contact [contact@openshield.net](mailto:contact@openshield.net).

**Purpose:** Document the reference lab setup and support pilot deployments
carried out with the OpenShield team.

**Audience:** OpenShield team members and technical participants working
with the team on an agreed pilot deployment.

# Before You Begin:

| Before proceeding with… | Confirm with the OpenShield team |
|---|---|
| Preparing the host and VMs | The designated hardware, storage, network configuration, and access method. |
| Installing the application | The approved RPM, its expected checksum, and the matching source revision. |
| Starting OpenShield | Completion of application deployment, database setup, and required configuration. |
| Connecting the scanner | Scanner account, SSH keys, host trust, and required tool versions. |
| Running an assessment | The authorized target and agreed assessment scope. |
**Target architecture**

```text
Lenovo ThinkCentre M70q
└── Proxmox VE
    ├── CentOS Stream 10 VM
    │   └── OpenShield server
    └── Kali Linux VM
        └── OpenShield scanner
```

This runbook reflects the working OpenShield lab build and the issues discovered during the original RPM recovery and validation.

---

# 1. Hardware Preflight

Recommended host:

- Lenovo ThinkCentre M70q
- Intel Core i5 12th Gen
- 32 GB RAM
- 256 GB M.2 SSD
- 1 GbE or faster Ethernet
- Intel virtualization enabled in BIOS/UEFI

Before installing Proxmox, enter BIOS/UEFI and confirm:

- Intel VT-x / Intel Virtualization Technology: **Enabled**
- Intel VT-d / IOMMU: **Enabled** if available
- UEFI boot: **Enabled**
- Secure Boot: disable if it prevents Proxmox installation
- Boot order allows USB installation media

---

# 2. Install Proxmox VE

Create a Proxmox installer USB and boot the Lenovo from it.

During installation:

- Install to the 256 GB M.2 SSD.
- Use a static management IP.
- Configure a valid hostname/FQDN.
- Configure gateway and DNS.

Example only:

```text
Hostname: pve01.lab.local
Management IP: 10.0.18.5/24
Gateway: 10.0.18.1
DNS: 8.8.8.8
```

After installation, browse to:

```text
https://10.0.18.5:8006 (Management IP Address)
```

---

# 3. Proxmox Repository and Update Setup

In the Proxmox UI:

```text
Node
→ Updates
→ Repositories
```

For a non-production lab:

- Disable the enterprise repository if no subscription is present.
- Enable the Proxmox no-subscription repository.
- Leave the standard Debian repositories enabled.

Then update the host:

```bash
apt update
apt full-upgrade
```

Reboot if the kernel or core Proxmox packages were upgraded:

```bash
reboot
```

After reboot:

```bash
pveversion -v
pvesm status
lvs -o lv_name,vg_name,lv_size,lv_attr,data_percent,metadata_percent
```

The 256 GB SSD is sufficient for the base CentOS and Kali lab, but snapshot growth must be monitored.

---

# 4. Suggested VM Resource Allocation

| VM | vCPU | RAM | Disk |
|---|---:|---:|---:|
| CentOS Stream 10 / OpenShield | 2 | 6 GB | 60 GB |
| Kali Linux Scanner | 2 | 4 GB | 60 GB |

This leaves RAM for Proxmox and future lab systems.

---

# 5. Upload Installation ISOs

Upload ISOs to:

```text
pve01
→ local
→ ISO Images
→ Upload
```

Required:

- CentOS Stream 10 x86_64 installer ISO
- Kali Linux amd64 installer ISO

Verify each ISO checksum before installation.

Example on Windows PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 -Path "C:\path\to\installer.iso"
```

Compare the result with the vendor-published SHA-256.

---

# 6. Create the CentOS Stream 10 VM

Top right corner -  Hit Create VM 

Recommended Proxmox configuration:

```text
*General*
Node: PVE01
VM ID: 100
Name: openshield-lab
Add to HA = Uncheck
Resource Pool: Blank
*OS*
Use CD/DVD disc image: 
Storage: Local
ISO Image: CentOS 10 Stream 10
Guest OS Type: Linux
Version : 7.x
*System*
Graphic card: Default
Machine: q35
Bios: OVMF (UEFI)
EFI Disk = Check
EFI Storage: local-lvm
Pre-Enroll keys: Uncheck
SCSI Controller: VirtIO SCSI single
Qemu Agent: Check
Add TPM: Uncheck
*Disk*
Bus/Device: SCSI / 0
Storage: local-lvm
Disk Size (GiB): 60
Cache: Default (No cache)
Discard: Uncheck
IO thread: Check
*CPU*
Sockets: 1
Cores: 2 
CPU type: host
*Memory*
RAM: 6144 MB
*Network*
Bridge: vmbr0
VLAN tag: no VLAN
Firewall: Check
Model: VirtIO (paravirtualized)
Mac address: auto
```

Install CentOS Stream 10 normally.
```text
Install CentOS (First Option)
Language: English
Software: Software Selection - Pick Minimal Install - Hit Done
System: Installation Destination - Pick 60 GiB - Hit Done
Network & Host Name: Hostname: openshield-deploy.lab - Hit Apply - Enable Network - Hit Done
User Settings
root: Keep disable
User: Add Full name and check add Administrative Privileges & Requires Password
Click Begin Installation
Click Reboot System
```

After installation:

```bash
login & password
sudo dnf update -y
sudo dnf install -y qemu-guest-agent openssh-server curl wget git
sudo dnf install -y firewalld python3 python3-pip openssl sqlite shadow-utils
sudo systemctl enable --now sshd
sudo systemctl enable --now qemu-guest-agent
```

Verify:

```bash
systemctl is-active sshd
systemctl is-active qemu-guest-agent
```

---

# 7. Configure the CentOS Management IP

Use a static address or DHCP reservation.

Working-lab example:

```text
OpenShield server: 10.0.18.45
Gateway: 10.0.18.1
DNS: 8.8.8.8
```

Identify the connection:

```bash
nmcli connection show
```

Configure it:

```bash
sudo nmcli connection modify "ens18" \
  ipv4.addresses 10.0.18.45/24 \
  ipv4.gateway 10.0.18.1 \
  ipv4.dns 8.8.8.8 \
  ipv4.method manual
```

Apply:

```bash
sudo nmcli connection up "ens18"
```

Verify:

```bash
ip -br address
ip route
```

---

# 8. Take a Clean CentOS Snapshot

Suggested snapshot:

```text
centos10-clean-01
```

Description:

```text
Clean CentOS Stream 10 installation.
Network, SSH, and QEMU guest agent verified.
OpenShield RPM not installed.
```

---

# 9. Transfer the OpenShield RPM

### Identifies the approved pilot package from team.
### Identify the package filename and version for that deployment.
### The team supplies the expected SHA-256 for that exact package.


Example:

```bash
scp openshield.rpm ptouch@10.0.18.45:/tmp/openshield.rpm
```

Verify:

```bash
ls -lh /tmp/openshield.rpm
```

---

# 10. RPM Preflight Validation

Do not install the RPM until these checks are complete.

## 10.1 SHA-256

```bash
sha256sum /tmp/openshield.rpm
```

Known SHA-256 from the original RPM Versiom 1.0.0:

```text
e7ab76cf948961e0fe97207eff2f2276910e0b25473bd70e7a6457562bdb9a83
```
## Stop if the checksum does not match
## 10.2 RPM Integrity and Signature

```bash
rpm -Kv /tmp/openshield.rpm
```

The original RPM passed digest checks but had no OpenPGP signature.

## 10.3 Package Metadata

```bash
rpm -qpi /tmp/openshield.rpm
```

Original metadata:

```text
Name: openshield-server
Version: 1.0.0
Release: 1.el10
Architecture: noarch
```

## 10.4 Dependencies

```bash
rpm -qpR /tmp/openshield.rpm
```

## 10.5 Included Files

```bash
rpm -qpl /tmp/openshield.rpm
```

Important paths:

```text
/opt/openshield
/usr/bin/openshield-setup
/usr/lib/systemd/system/openshield.service
/etc/openshield/openshield.env.example
/var/lib/openshield
```

## 10.6 RPM Installation Scripts

```bash
rpm -qp --scripts /tmp/openshield.rpm
```

Review all scriptlets before installation.

---

# 11. Install the OpenShield RPM

```bash
sudo dnf install -y /tmp/openshield.rpm
```

Verify:

```bash
rpm -q openshield-server
ls -l /opt/openshield
command -v openshield-setup
id openshield
```

Expected outputs:

```text
openshield-server-1.0.0-1.el10.noarch
total 4
drwxr-xr-x. 3 root root
/usr/bin/openshield-setup
uid=994(openshield) gid=994(openshield) groups=994(openshield)
```
## 12. Download the Team-Approved Source and Prepare the Python Runtime

**Run on:** The CentOS Stream 10 OpenShield VM, using the designated administrator account with sudo access.

This section prepares a fresh lab VM for a team-assisted pilot. The OpenShield team selects the package and matching source revision. Application deployment, database setup, and required configuration are completed with the team before service startup.

### 12.1 Before downloading

Confirm the following with the OpenShield team:

- The approved OpenShield RPM from Section 11 is installed on this CentOS VM.
- The team has supplied the full 40-character Git commit SHA selected for this deployment.
- The VM can reach GitHub and the approved Python package index over HTTPS.
- Git is installed, and the selected baseline uses Python 3.12.
- A clean-VM checkpoint or recoverable backup exists before runtime provisioning.
- This is a fresh runtime setup. An existing installation requires team review before proceeding.

Use the administrator's account for the repository checkout. Keep the same CentOS terminal open throughout Section 12.

### 12.2 Public repository access

The public repository is available at:

<https://github.com/patricktouch/openshield-platform>

These instructions use HTTPS to download the repository. A GitHub account, personal access token, or repository deploy key is not required for this public download.

The CentOS-to-Kali scanner SSH key is separate. The scanner key instructions later in this runbook still apply.

### 12.3 Set the team-approved revision

Replace the placeholder below with the full 40-character commit SHA supplied by the OpenShield team. Confirm that this revision matches the approved package and pilot deployment plan.

```bash
OPENSHIELD_RELEASE_COMMIT="REPLACE_WITH_TEAM_APPROVED_40_CHARACTER_COMMIT"
OPENSHIELD_REPO_DIR="$HOME/src/openshield-platform"
```

The placeholder intentionally prevents the next step from proceeding until a revision has been selected. Keep these variables available in this terminal for the remaining steps.

### 12.4 Download and check out the selected revision

The destination must be new. If it already exists, stop and have the team review that checkout.

```bash
(
    set -euo pipefail
    : "${OPENSHIELD_RELEASE_COMMIT:?Complete Section 12.3 first.}"
    : "${OPENSHIELD_REPO_DIR:?Complete Section 12.3 first.}"

    if [[ ! "$OPENSHIELD_RELEASE_COMMIT" =~ ^[0-9a-fA-F]{40}$ ]]; then
        echo "STOP: set the full commit SHA supplied by the team." >&2
        exit 1
    fi
    openshield_expected_commit="${OPENSHIELD_RELEASE_COMMIT,,}"

    if [[ -e "$OPENSHIELD_REPO_DIR" || -L "$OPENSHIELD_REPO_DIR" ]]; then
        echo "STOP: the repository destination already exists. Contact the team." >&2
        exit 1
    fi

    mkdir -p "$(dirname -- "$OPENSHIELD_REPO_DIR")"
    git clone --no-checkout --branch main --single-branch \
        https://github.com/patricktouch/openshield-platform.git \
        "$OPENSHIELD_REPO_DIR"

    cd "$OPENSHIELD_REPO_DIR"
    openshield_resolved_commit="$(git rev-parse --verify --end-of-options "${openshield_expected_commit}^{commit}")"

    if [[ "$openshield_resolved_commit" != "$openshield_expected_commit" ]]; then
        echo "STOP: the supplied SHA must identify the selected commit itself." >&2
        exit 1
    fi

    if ! git merge-base --is-ancestor "$openshield_expected_commit" origin/main; then
        echo "STOP: the selected commit is not in the downloaded main history." >&2
        exit 1
    fi

    git checkout --detach "$openshield_expected_commit"
    git --no-pager log -1 --format='Commit: %H%nDate: %cI%nSubject: %s'
    echo "PASS: the selected source revision is checked out."
)
```

Continue only if the block prints PASS. On any error, stop and contact the team before proceeding. Preserve the error message and the existing checkout for review.

A detached checkout is intentional: the source files correspond to the selected commit. These checks confirm the revision's identity and presence in the downloaded history; the team supplies the deployment decision. Future deployments require another team-selected revision.

### 12.5 Verify the checkout and required files

```bash
(
    set -euo pipefail
    : "${OPENSHIELD_RELEASE_COMMIT:?Complete Section 12.3 in this terminal.}"
    : "${OPENSHIELD_REPO_DIR:?Complete Section 12.3 in this terminal.}"

    if [[ ! "$OPENSHIELD_RELEASE_COMMIT" =~ ^[0-9a-fA-F]{40}$ ||
          ! -d "$OPENSHIELD_REPO_DIR/.git" ]]; then
        echo "STOP: the selected revision or repository checkout is missing." >&2
        exit 1
    fi

    cd "$OPENSHIELD_REPO_DIR"
    openshield_origin="$(git remote get-url origin)"
    openshield_head="$(git rev-parse HEAD)"
    openshield_changes="$(git status --porcelain)"

    if [[ "$openshield_origin" != "https://github.com/patricktouch/openshield-platform.git" ||
          "$openshield_head" != "${OPENSHIELD_RELEASE_COMMIT,,}" ||
          -n "$openshield_changes" ]]; then
        echo "STOP: repository identity, revision, or working files do not match." >&2
        exit 1
    fi

    for openshield_file in \
        backend/requirements.lock.txt \
        tools/setup-python-runtime.sh \
        packaging/systemd/10-runtime.conf
    do
        if [[ ! -s "$openshield_file" ]]; then
            echo "STOP: required file is missing or empty: $openshield_file" >&2
            exit 1
        fi
    done

    echo "PASS: the selected checkout is unchanged and required files are present."
)
```

Continue only if the block prints PASS. Keep the runtime script, dependency snapshot, and systemd configuration together in this checkout.

### 12.6 Review the runtime script with the team

Read the complete script and dependency snapshot:

```bash
(
    set -euo pipefail
    : "${OPENSHIELD_REPO_DIR:?Complete Section 12.3 in this terminal.}"
    cd "$OPENSHIELD_REPO_DIR"

    cat tools/setup-python-runtime.sh
    cat backend/requirements.lock.txt
    bash -n tools/setup-python-runtime.sh
)
```

The currently documented runtime script removes and recreates `/opt/openshield/venv`. The next step therefore refuses to proceed if that path already exists.

The team must confirm the selected script's behavior before it is run with sudo. `bash -n` checks shell syntax only. If the selected revision differs from the documented procedure, have the team reconcile the instructions first.

### 12.7 Provision a fresh runtime

Proceed after the team has reviewed the selected script. This block checks the checkout again, verifies the prerequisites, and preserves an existing virtual environment by stopping before installation.

```bash
(
    set -euo pipefail
    : "${OPENSHIELD_RELEASE_COMMIT:?Complete Section 12.3 in this terminal.}"
    : "${OPENSHIELD_REPO_DIR:?Complete Section 12.3 in this terminal.}"

    if [[ ! "$OPENSHIELD_RELEASE_COMMIT" =~ ^[0-9a-fA-F]{40}$ ||
          ! -d "$OPENSHIELD_REPO_DIR/.git" ]]; then
        echo "STOP: the selected revision or repository checkout is missing." >&2
        exit 1
    fi

    cd "$OPENSHIELD_REPO_DIR"
    openshield_origin="$(git remote get-url origin)"
    openshield_head="$(git rev-parse HEAD)"
    openshield_changes="$(git status --porcelain)"

    if [[ "$openshield_origin" != "https://github.com/patricktouch/openshield-platform.git" ||
          "$openshield_head" != "${OPENSHIELD_RELEASE_COMMIT,,}" ||
          -n "$openshield_changes" ]]; then
        echo "STOP: repository identity, revision, or working files do not match." >&2
        exit 1
    fi

    for openshield_file in \
        backend/requirements.lock.txt \
        tools/setup-python-runtime.sh \
        packaging/systemd/10-runtime.conf
    do
        if [[ ! -s "$openshield_file" ]]; then
            echo "STOP: required file is missing or empty: $openshield_file" >&2
            exit 1
        fi
    done

    python3 -c 'import sys; assert sys.version_info[:2] == (3, 12), "This baseline expects Python 3.12"'
    rpm -q openshield-server >/dev/null
    bash -n tools/setup-python-runtime.sh

    sudo -v
    if sudo test -e /opt/openshield/venv || sudo test -L /opt/openshield/venv; then
        echo "STOP: an OpenShield virtual environment already exists. Contact the team." >&2
        exit 1
    fi

    sudo systemctl stop openshield
    sudo bash tools/setup-python-runtime.sh
    /opt/openshield/venv/bin/python -m pip check
    echo "PASS: Python dependencies are provisioned. Team deployment handoff is next."
)
```

Expected dependency-check output:

```text
No broken requirements found.
```

Continue only if the block completes successfully and prints its final PASS message. `pip check` checks dependency compatibility; application and scanner validation are separate steps.

If provisioning fails, stop and contact the team with the error. Preserve the partially prepared environment for review. After the service has been stopped, keep it stopped until the deployment handoff is complete.

### 12.8 Team deployment handoff before startup

Completing this section downloads the selected source and prepares Python dependencies in `/opt/openshield/venv`.

Cloning the repository into the administrator's home directory does not deploy the matching application files, templates, or database changes into the installed application.

> **Stop here for the OpenShield team handoff.**
>
> The team must complete or confirm the approved application deployment, database setup or migrations, and required configuration before service startup.
>
> Record the deployed revision and the team's completion confirmation before continuing to the startup checks in Section 15.

With the team, confirm:

- The application files and templates match the selected pilot revision.
- The required database initialization or migrations are complete.
- The required configuration is in place.
- The systemd override and configuration steps in Sections 13 and 14 are complete.

Keep OpenShield stopped until these items are complete. Continue to the startup checks in Section 15 after the team confirms readiness.

### Section 12 references

- [GitHub: About remote repositories](https://docs.github.com/en/get-started/git-basics/about-remote-repositories)
- [Git: git clone](https://git-scm.com/docs/git-clone)
- [Git: git checkout](https://git-scm.com/docs/git-checkout)
- [pip: pip check](https://pip.pypa.io/en/stable/cli/pip_check/)
---
Revision prepared: 2026-10-29. Commands require execution and validation on the new VM; no remote deployment was performed when authoring this section.

---
# 13. Apply the Systemd Runtime Override

View:

```text
cd "$HOME/src/openshield-platform"
cat packaging/systemd/10-runtime.conf
```

Contents:

```ini
[Service]
ExecStart=
ExecStart=/opt/openshield/venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8443
UMask=0077
```

Reload:

```bash
sudo systemctl daemon-reload
```

Verify:

```bash
sudo systemctl show openshield \
  -p ExecStart \
  -p DropInPaths \
  -p User \
  -p Group \
  -p WorkingDirectory
```

Expected characteristics: ( Hit q to exit)

```text
User=openshield
Group=openshield
WorkingDirectory=/opt/openshield/backend
ExecStart=/opt/openshield/venv/bin/python ... --host 127.0.0.1 --port 8443
```

---

# 14. Create the Environment File

If needed:

```bash
sudo install -o root -g root -m 600 /dev/null \
  /etc/openshield/openshield.env
```

Do not commit secrets or API keys to Git.

---
# 15. Start and Validate OpenShield

**Release gate:** downloading the repository and provisioning the venv do not replace
the RPM-installed application. Confirm that the intended reviewed application files
and any required database changes have been deployed before claiming replication of
the repaired baseline. The commands below validate the application actually installed.

```bash
sudo systemctl start openshield
```
```bash
sudo systemctl status openshield --no-pager -l
```

Verify listener:

```bash
sudo ss -lntp | grep ':8443'
```

Expected:

```text
127.0.0.1:8443
```

Health check:

```bash
curl -i http://127.0.0.1:8443/health
```

Expected body:

```json
{"status":"healthy"}
```

Dashboard:

```bash
curl -o /dev/null -s -w 'HTTP %{http_code}\n' \
  http://127.0.0.1:8443/
```

Expected:

```text
HTTP 200
```

---


# 16. Access the Dashboard from a Workstation

Create an SSH tunnel:

```bash
ssh -N -L 127.0.0.1:18443:127.0.0.1:8443 user@10.0.18.45
```

Browse to:

```text
http://127.0.0.1:18443/
```

---

# 17. Create the Kali Linux VM

Recommended Proxmox configuration:

```text
*General*
Node: PVE01
VM ID: 101
Name: kali-scanner01
Add to HA = Uncheck
Resource Pool: Blank
*OS*
Use CD/DVD disc image: 
Storage: Local
ISO Image: Kali-Linux
Guest OS Type: Linux
Version : 7.x
*System*
Graphic card: Default
Machine: q35
Bios: OVMF (UEFI)
EFI Disk = Check
EFI Storage: local-lvm
Pre-Enroll keys: Uncheck
SCSI Controller: VirtIO SCSI single
Qemu Agent: Check
Add TPM: Uncheck
*Disk*
Bus/Device: SCSI / 0
Storage: local-lvm
Disk Size (GiB): 60
Cache: Default (No cache)
Discard: Uncheck
IO thread: Check
*CPU*
Sockets: 1
Cores: 2 
Type: host
*Memory*
RAM: 6144 MB
*Network*
Bridge: vmbr0
VLAN tag: no VLAN
Firewall: Check
Model: VirtIO (paravirtualized)
Mac address: auto
```

Install Kali using the standard amd64 installer ISO.

Suggested choices:

```text
Hostname: kali-scanner01
Domain name: Blank
User: Any
Clock: Any
Partitioning: Guided - use entire disk
Partition Disk: Default SCSII / All Files in one partition > Continue > Yes
Software Selection: Check Xfce + Top 10 tools + Standard Default tools / leave the rest uncheck
```

After installation:

```bash
sudo apt update
sudo apt full-upgrade
sudo dpkg --audit
sudo apt-get check
```

Install management packages:

```bash
sudo apt install -y qemu-guest-agent openssh-server
sudo systemctl enable --now ssh
sudo systemctl start qemu-guest-agent
```

Verify:

```bash
systemctl is-active ssh
systemctl is-active qemu-guest-agent
```

---

# 18. Configure the Kali Scanner IP

Use a DHCP reservation or static address.

Working-lab example:

```text
Kali scanner: 10.0.18.7
```

Verify:

```bash
hostname -I
ip route
```

---

# 19. Take a Clean Kali Snapshot

Suggested snapshot:

```text
01-kali-clean
```

Description:

```text
Kali scanner baseline.
System updated.
SSH and QEMU guest agent active.
No OpenShield scanner integration configured yet.
```

---

# 20. Create the OpenShield Scanner Account

On Kali:

```bash
sudo useradd --create-home --user-group --shell /bin/bash openshield-scan
```

Create its SSH directory:

```bash
sudo install -d \
  -o openshield-scan \
  -g openshield-scan \
  -m 0700 \
  /home/openshield-scan/.ssh
```

Verify:

```bash
id openshield-scan
```

---

# 21. Create the OpenShield SSH Key

On CentOS:

```bash
sudo -u openshield ssh-keygen \
  -t ed25519 \
  -f /var/lib/openshield/id_ed25519 \
  -N '' \
  -C 'openshield-lab-to-kali-scanner01'
```

Protect the private key:

```bash
sudo chmod 600 /var/lib/openshield/id_ed25519
```

Never copy the private key into Git.

---

# 22. Authorize the OpenShield Public Key on Kali Machine

Install the public key in:

```text
/home/openshield-scan/.ssh/authorized_keys
```

Recommended restriction:

```text
from="OPENSHIELD_SERVER_IP",restrict
```

Example:

```text
from="10.0.18.45",restrict
```

Set permissions:

```bash
sudo chown openshield-scan:openshield-scan \
  /home/openshield-scan/.ssh/authorized_keys

sudo chmod 600 \
  /home/openshield-scan/.ssh/authorized_keys
```

---

# 23. Test CentOS-to-Kali SSH

From CentOS:

```bash
sudo -u openshield -H ssh \
  -T \
  -i /var/lib/openshield/id_ed25519 \
  -o IdentitiesOnly=yes \
  -o IdentityAgent=none \
  -o PreferredAuthentications=publickey \
  -o StrictHostKeyChecking=yes \
  -o BatchMode=yes \
  -o ConnectTimeout=5 \
  openshield-scan@KALI_IP \
  'hostname && whoami'
```

Expected:

```text
kali-scanner01
openshield-scan
```

Then:

```bash
echo $?
```

Expected:

```text
0
```

---

# 24. Scanner Tool Scope

MVP scanner tools:

```text
Nmap
Nuclei
Nikto
WhatWeb
SSLScan
```

Intentionally excluded from current MVP:

```text
testssl.sh
```

Verify tools:

```bash
command -v nmap
command -v nuclei
command -v nikto
command -v whatweb
command -v sslscan
```

Install only missing tools that are part of the approved scope.

---

# 25. Register Kali in OpenShield

In **Kali Scanner Management**, enter:

```text
Scanner Name: kali-scanner01
Kali IP Address: KALI_IP
SSH Port: 22
Username: openshield-scan
```

Click:

```text
Test Connection & Discover Tools
```

Expected:

- Connection succeeds.
- Scanner becomes `Online`.
- Tool inventory is populated.
- Scanner appears in the Security Scans page.

---

# 26. Baseline Functional Test

Use an explicitly authorized lab target.

Recommended first profile:

```text
Discovery - Nmap Top 100 Ports + Service Detection
```

Expected OpenShield command:

```text
nmap -sT -sV --top-ports 100 -oX - TARGET_IP
```

Validate:

- Scan starts successfully.
- Remote Kali execution works.
- Nmap exits with status 0.
- Raw XML is retained.
- Services are parsed.
- Results are stored in SQLite.
- Scan details appear in the UI.
- Results remain after an OpenShield restart.

Store test evidence under:

```text
docs/validation/
```

Example:

```text
FUNC-SCAN-001-PASS.md
```

---

# 27. Recommended Snapshot Sequence

```text
01-centos10-clean
02-rpm-installed
03-python-runtime-validated
04-systemd-runtime-validated
05-smoke-test-validated
06-schema-baseline

01-kali-clean
02-kali-openshield-ssh
```

On a 256 GB SSD, periodically review snapshot growth and remove only checkpoints that are no longer required.

---

# 28. Final Baseline Checklist

## Proxmox

- [ ] Proxmox installed and updated
- [ ] Lab repositories configured
- [ ] Storage capacity verified
- [ ] CentOS VM created
- [ ] Kali VM created

## CentOS / OpenShield

- [ ] CentOS Stream 10 installed
- [ ] Stable management IP configured
- [ ] SSH active
- [ ] QEMU guest agent active
- [ ] Clean snapshot taken
- [ ] RPM SHA-256 recorded
- [ ] RPM integrity checked
- [ ] RPM metadata reviewed
- [ ] RPM dependencies reviewed
- [ ] RPM contents reviewed
- [ ] RPM scriptlets reviewed
- [ ] RPM installed
- [ ] Python venv provisioned
- [ ] `pip check` passes
- [ ] systemd override applied
- [ ] OpenShield bound to `127.0.0.1:8443`
- [ ] `/health` returns healthy
- [ ] Dashboard returns HTTP 200

## Kali

- [ ] Kali installed and updated
- [ ] `dpkg --audit` clean
- [ ] `apt-get check` clean
- [ ] SSH active
- [ ] QEMU guest agent active
- [ ] Clean snapshot taken
- [ ] `openshield-scan` account created
- [ ] OpenShield public key authorized
- [ ] Service-account SSH succeeds
- [ ] MVP scanner tools verified

## OpenShield Integration

- [ ] Kali scanner registers successfully
- [ ] Scanner status shows Online
- [ ] Tool inventory is accurate
- [ ] Authorized lab asset added
- [ ] Nmap discovery test completes
- [ ] Raw scanner output retained
- [ ] Parsed services match manual verification
- [ ] Results persist after application restart

---

# 29. Operational Notes

- Do not store private SSH keys, live databases, API keys, credentials, or tokens in Git.
- Do not scan systems without explicit authorization.
- Keep the lab on isolated or controlled network segments where possible.
- A successful `/health` response proves service availability, not complete application functionality.
- An open port is an exposure, not automatically a vulnerability.
- Record exact versions, timestamps, SHA-256 hashes, and validation evidence.
- The original teammate RPM was unsigned; preserve its checksum and provenance information.
- Keep the reviewed OpenShield Git repository as the source of truth for runtime fixes, schema fixes, and validation documentation.
