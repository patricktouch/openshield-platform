# OpenShield Lab Build Runbook
## Lenovo ThinkCentre M70q: Proxmox + CentOS Stream 10 + Kali Linux

**Purpose:** Reproduce the OpenShield lab on a Lenovo ThinkCentre M70q with an Intel Core i5 12th Gen CPU, 32 GB RAM, and a 256 GB M.2 SSD.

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

---
# 12. Download the Reviewed Repository and Provision the Python Runtime

**Run this section inside the CentOS Stream 10 OpenShield VM, as your normal sudo-capable administrator. Do not run it on the Proxmox host, Kali, or Windows.**

The original RPM does not install the application's Python dependencies. The repository supplies the runtime script and its matching dependency snapshot. Download them together from one reviewed commit; do not combine individually downloaded files from different revisions.

This is a fresh-lab provisioning procedure, not an in-place production upgrade or an approval for production use. The current private repository could not be retrieved while preparing this revision. Patrick must identify the reviewed commit and the installer must inspect its script before execution.

## 12.1 Before downloading

Patrick must provide a **full 40-character Git commit SHA** for the reviewed baseline on `main`. A SHA identifies the chosen revision; it does not, by itself, prove that the code was reviewed or signed. Do not automatically select whichever commit is newest.

Required access and prerequisites:

- The OpenShield RPM from Section 11 is installed on this CentOS VM.
- The VM can reach GitHub over SSH and the approved Python package index over HTTPS.
- The repository owner can add a read-only deploy key to `patricktouch/openshield-platform`.
- A clean-VM checkpoint or recoverable backup exists before runtime provisioning.
- Use the administrator's account for Git; do not give the running `openshield` service GitHub credentials.


## 12.2 Create a separate repository-download key

A GitHub deploy key can be limited to one repository and left read-only. This keeps repository download access separate from a developer's personal GitHub credentials. [R1]

**Do not reuse `/var/lib/openshield/id_ed25519`. That key is for CentOS-to-Kali scanner access.**

Run this block on CentOS:

```bash
(
    set -euo pipefail
    install -d -m 0700 "$HOME/.ssh"
    KEY="$HOME/.ssh/openshield_repo_ed25519"

    if [[ -e "$KEY" || -L "$KEY" || -e "$KEY.pub" ]]; then
        echo "STOP: repository key files already exist. Do not overwrite them." >&2
        exit 1
    fi

    ssh-keygen -t ed25519 -f "$KEY" \
      -C "$(hostname)-openshield-repo-readonly"
)
```

Choose a passphrase when prompted for this interactive installation. Enter it when Git/SSH requests it. If an approved key already exists, keep it and verify its registration instead of creating another one.

Display **only the public key**:openshield1

```bash
cat "$HOME/.ssh/openshield_repo_ed25519.pub"
```

Send that one public-key line to Patrick through the agreed channel. Do not send the file without `.pub`.

## 12.3 Patrick: grant read-only access in GitHub

In the `patricktouch/openshield-platform` repository, open:

```text
Settings -> Deploy keys -> Add deploy key
```

Enter:

```text
Title: M70q-OpenShield-ReadOnly
Key:   the complete public-key line from Section 12.2
Allow write access: UNCHECKED
```

Save the key. Keep the repository private. Use a separate key for each deployment machine and remove its deploy key from GitHub when that machine is retired. [R1]

This grants repository source access to the machine; it is not a scanner authorization and does not grant access to arbitrary other repositories.

## 12.4 Test GitHub access and verify the server identity

On CentOS:

```bash
ssh -T \
  -i "$HOME/.ssh/openshield_repo_ed25519" \
  -o IdentitiesOnly=yes \
  -o IdentityAgent=none \
  -o HostKeyAlgorithms=ssh-ed25519 \
  -o StrictHostKeyChecking=ask \
  git@github.com
```

Before accepting a new host key, compare its fingerprint with GitHub's official fingerprint page. The Ed25519 fingerprint published when this revision was prepared was: [R2]

```text
SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU
```

If it differs, stop and verify through GitHub's official documentation; do not bypass the warning. The expected success message confirms authentication and says that GitHub does not provide shell access. This SSH test normally exits with status **1 even on successful authentication**; do not mistake that for the status convention of your Kali remote-command test. [R3]

If access is denied, check which public key was registered and that it belongs to this repository. Do not share a GitHub password or make the repository public to solve authentication.

## 12.5 Clone the repository and select the approved revision

Download to the administrator's home directory, not directly over `/opt/openshield`:

```bash
mkdir -p "$HOME/src"

GIT_SSH_COMMAND="ssh -i \"$HOME/.ssh/openshield_repo_ed25519\" -o IdentitiesOnly=yes -o IdentityAgent=none -o HostKeyAlgorithms=ssh-ed25519 -o StrictHostKeyChecking=yes" \
  git clone --no-checkout --branch main --single-branch \
  git@github.com:patricktouch/openshield-platform.git \
  "$HOME/src/openshield-platform"
```

This downloads the repository history without checking out a moving branch tip as the deployment version. No repository application code is run by these instructions during this download. If the destination already exists, stop and inspect it; do not delete it or force a reset. [R4]

Keep this terminal session open. Enter the approved SHA when prompted:

```bash
# Fixed repository revision selected for this deployment.
RELEASE_COMMIT="fc84823bd35638d678352ed4070a05e5074640ee"

# Validate and check out the revision without interactive prompts.
if cd "$HOME/src/openshield-platform" &&
   [[ "$RELEASE_COMMIT" =~ ^[0-9a-fA-F]{40}$ ]] &&
   git rev-parse --verify --end-of-options "${RELEASE_COMMIT}^{commit}" >/dev/null &&
   git merge-base --is-ancestor "$RELEASE_COMMIT" origin/main &&
   git checkout --detach "$RELEASE_COMMIT" &&
   [[ "$(git rev-parse HEAD)" == "$RELEASE_COMMIT" ]] &&
   git --no-pager log -1 --format='Commit: %H%nDate: %cI%nSubject: %s'; then
    printf '\nPASS: selected repository revision is checked out.\n'
else
    printf '\nSTOP: repository checkout or validation failed. Do not continue.\n' >&2
fi
```

Stop if this block reports an error. A detached checkout is intentional: the working files now correspond to the specified commit rather than a branch that can advance. Being in `main` history is an additional consistency check, not proof of approval. [R5]

Do not run `git pull` to choose deployment versions. A future change needs another approved revision and validation.

## 12.6 Verify the files and review the runtime script

From the downloaded repository root:

```bash
cd "$HOME/src/openshield-platform"

ls -l \
  backend/requirements.lock.txt \
  tools/setup-python-runtime.sh \
  packaging/systemd/10-runtime.conf

git status --short
cat tools/setup-python-runtime.sh
cat backend/requirements.lock.txt
bash -n tools/setup-python-runtime.sh
```

All named files must exist and be nonempty. `git status --short` should show no changes in this fresh checkout. `bash -n` checks shell syntax without running the installer; it is not a security review.

**Read the complete script before using sudo.** The earlier script built in this project removes and recreates `/opt/openshield/venv`. Do not run that version over a working installation without a separate maintenance and rollback plan. If the selected revision behaves differently, have Patrick review and update these instructions before execution.

The directory layout matters:

```text
~/src/openshield-platform/
|-- backend/requirements.lock.txt
|-- tools/setup-python-runtime.sh
`-- packaging/systemd/10-runtime.conf
```

The script and dependency snapshot must come from this same checkout. Do not copy just the shell script into `/tmp` and expect its relative repository paths to exist.

## 12.7 Provision a fresh runtime, with an overwrite guard

The block below refuses to replace an existing virtual environment. It is deliberately intended for the new replication VM only.

After reviewing the script, run:

```bash
(
    set -euo pipefail
    cd "$HOME/src/openshield-platform"

    if [[ ! -s tools/setup-python-runtime.sh || ! -s backend/requirements.lock.txt ]]; then
        echo "STOP: the runtime script or dependency snapshot is missing/empty." >&2
        exit 1
    fi

    if [[ -n "$(git status --porcelain)" ]]; then
        echo "STOP: checkout is modified. Use the reviewed, unchanged files." >&2
        exit 1
    fi

    python3 -c 'import sys; assert sys.version_info[:2] == (3, 12), "This baseline expects Python 3.12"'
    rpm -q openshield-server >/dev/null
    bash -n tools/setup-python-runtime.sh

    if sudo test -e /opt/openshield/venv || sudo test -L /opt/openshield/venv; then
        echo "STOP: /opt/openshield/venv already exists. Do not rebuild it blindly." >&2
        exit 1
    fi

    sudo systemctl stop openshield
    sudo bash tools/setup-python-runtime.sh
    /opt/openshield/venv/bin/python -m pip check
)
```

The snapshot still requires downloads from the configured Python package index. Do not independently upgrade pip or application packages after installation merely to remove an upgrade notice. Record the tested versions instead.

Expected dependency-check output:

```text
No broken requirements found.
```

`pip check` validates dependency compatibility, not application functionality or absence of security vulnerabilities. [R6]

If provisioning fails, leave OpenShield stopped and preserve the error. Do not delete the partially built environment or rerun the script without reviewing the failure.

## 12.8 What is complete, and what still needs deployment

This section downloads a reviewed source revision and provisions its Python dependencies at:

```text
/opt/openshield/venv
```

**Cloning into `~/src/openshield-platform` does not deploy newer `backend/main.py`, templates, or schema repairs into `/opt/openshield/backend`.** The runtime script's reviewed behavior must be checked; do not assume it deploys those files.

Continue to Section 13 to install the reviewed systemd drop-in. Before claiming the complete repaired baseline is reproduced, Patrick must also supply the approved application-file deployment/migration procedure or an updated source-built RPM for that same release. A working virtual environment alone leaves the original RPM's application code unchanged.

Keep OpenShield stopped until its matching application files, configuration, and database plan have been verified. Do not run `openshield-setup` as a substitute for these steps, and do not run unreviewed download-to-shell pipelines.

### Section 12 references

- [R1] GitHub, Managing deploy keys: https://docs.github.com/en/authentication/connecting-to-github-with-ssh/managing-deploy-keys
- [R2] GitHub, SSH key fingerprints: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints
- [R3] GitHub, Testing your SSH connection: https://docs.github.com/en/authentication/connecting-to-github-with-ssh/testing-your-ssh-connection
- [R4] Git, git-clone: https://git-scm.com/docs/git-clone
- [R5] Git, git-checkout: https://git-scm.com/docs/git-checkout
- [R6] pip, pip check: https://pip.pypa.io/en/stable/cli/pip_check/
- [R7] pip, pip freeze: https://pip.pypa.io/en/stable/cli/pip_freeze/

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
