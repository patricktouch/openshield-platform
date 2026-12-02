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

# 12. Runtime Gap Found in the Original RPM *** ADD 12 a from v2.md *** Confirmed working

The original RPM does not provision all Python dependencies required by the backend.

Use the reviewed OpenShield repository to create the validated Python runtime.

Expected repository files include:

```text
backend/requirements.lock.txt
tools/setup-python-runtime.sh
```

Run:

```bash
sudo bash tools/setup-python-runtime.sh
```

Validated venv path:

```text
/opt/openshield/venv
```

Validate:

```bash
/opt/openshield/venv/bin/python -m pip check
```

Expected:

```text
No broken requirements found.
```

---

# 13. Apply the Systemd Runtime Override Continue after v2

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

# 15. Start and Validate OpenShield ** Fail here

```bash
sudo systemctl start openshield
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

# 17. Create the Kali Linux VM (Done)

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

# 19. Take a Clean Kali Snapshot (Snap shot 1)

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

# 21. Create the OpenShield SSH Key (done)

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
