# OpenShield On-Prem Deployment Runbook

Version: 1.1 (for OpenShield v1.2, Ansible deployment)
Audience: Anyone on the OpenShield team building a new OpenShield appliance
Goal: Go from a blank mini-rack server to a working OpenShield scan using only this runbook and the GitHub repository.

---

## How to Use This Runbook

- Follow the phases in order. Each phase ends with an **exit check**. Do not move on until it passes.
- Anything in `<ANGLE_BRACKETS>` is a placeholder. Replace it with your environment's value and record it in the build log (Appendix A).
- If a step fails or differs from what is written, stop, fix the runbook in a pull request, and then continue. The runbook must always match reality.
- Never commit passwords, SSH private keys, API tokens, or client scan data to GitHub.

### Architecture at a Glance

```
            Bare-metal mini-rack server (32 GB RAM / 256 GB storage)
 ┌──────────────────────────────────────────────────────────────────┐
 │  Proxmox VE (hypervisor)                                         │
 │                                                                  │
 │  ┌───────────────────────────┐      ┌─────────────────────────┐  │
 │  │ VM 101: openshield-core   │ SSH  │ VM 102: openshield-scan │  │
 │  │ CentOS Stream 10          │ ───► │ Kali Linux              │  │
 │  │ Front end + back end      │      │ Nmap, Nuclei, tools     │  │
 │  │ Database                  │      │ Restricted runner user  │  │
 │  └───────────────────────────┘      └─────────────────────────┘  │
 │        vmbr0 (management)              vmbr1 (scan network)      │
 └──────────────────────────────────────────────────────────────────┘
```

### The Four Layers

| Layer | Component | Built by | Source of truth in GitHub |
|---|---|---|---|
| 0 | Proxmox on bare metal | Manual install (this runbook) | `docs/deploy/` runbook + build log |
| 1 | CentOS and Kali VMs | Manual first, then templates (optional: Terraform) | `infra/proxmox/` VM specs |
| 2 | OS configuration | Ansible playbooks | `infra/ansible/` |
| 3 | OpenShield application | Tagged release deployed by Ansible | `backend/`, release tags |

---

## Phase 0: Prerequisites

### 0.1 Hardware

| Item | Minimum | Notes |
|---|---|---|
| CPU | 4 cores with virtualization (Intel VT-x / AMD-V) | Enable in BIOS/UEFI |
| RAM | 32 GB | Proxmox ~4 GB, CentOS 12 GB, Kali 8 GB, headroom ~8 GB |
| Storage | 256 GB SSD | Proxmox ~32 GB, CentOS 100 GB, Kali 80 GB, rest for ISOs/backups |
| NICs | 1 required, 2 recommended | NIC 1 = management, NIC 2 = scan network |
| USB drive | 8 GB+ | For the Proxmox installer |

### 0.2 Accounts and Access

- [ ] GitHub account added to the OpenShield organization/repo with at least read access
- [ ] SSH key registered with GitHub (`ssh -T git@github.com` succeeds)
- [ ] Access to the team password manager (for Proxmox root, VM accounts, Ansible Vault password)

### 0.3 Admin Workstation Tools

Install on the laptop you will build from:

```bash
# Fedora/CentOS/RHEL
sudo dnf install -y git ansible-core python3 openssh-clients

# Debian/Ubuntu/Kali
sudo apt update && sudo apt install -y git ansible python3 openssh-client

# Ansible collections used by the playbooks
ansible-galaxy collection install ansible.posix community.general
```

### 0.4 Download Installers

| Image | Where | Verify |
|---|---|---|
| Proxmox VE ISO (current release) | proxmox.com/downloads | Compare SHA256 to the published checksum |
| CentOS Stream 10 ISO (x86_64, boot or DVD) | centos.org/download | Compare SHA256 |
| Kali Linux installer ISO (x86_64) | kali.org/get-kali | Compare SHA256 |

```bash
sha256sum <downloaded.iso>
```

### 0.5 Network Plan (fill in before you start)

| Item | Value |
|---|---|
| Management subnet / gateway | `<10.0.10.0/24>` / `<10.0.10.1>` |
| Proxmox host IP | `<10.0.10.5>` |
| openshield-core (CentOS) IP | `<10.0.10.20>` |
| openshield-scan (Kali) mgmt IP | `<10.0.10.21>` |
| Scan network bridge / subnet | `vmbr1` / `<target subnet>` |
| DNS server | `<10.0.10.1>` |
| Hostnames | `pve-<site>`, `openshield-core`, `openshield-scan` |

**Exit check 0:** Hardware ready, ISOs verified, network plan filled in, GitHub access confirmed.

---

## Phase 1: Install Proxmox VE (Layer 0)

### 1.1 BIOS/UEFI Settings

- Enable Intel VT-x/VT-d or AMD-V/AMD-Vi
- Set boot order to USB first (for install only)
- Disable Secure Boot if the installer fails to boot

### 1.2 Create the Installer USB

```bash
# Linux/macOS — replace /dev/sdX with your USB device (double-check, this erases it)
sudo dd if=proxmox-ve_<version>.iso of=/dev/sdX bs=4M status=progress conv=fsync
```
On Windows, use Rufus (DD mode) or balenaEtcher.

### 1.3 Run the Installer

1. Boot from USB → **Install Proxmox VE (Graphical)**
2. Target disk: the 256 GB SSD. Filesystem: `ext4` (simple) or `zfs (RAID0)` for single disk
3. Country/time zone: `America/Los_Angeles` (or site time zone)
4. Root password: generate a strong one, store it in the password manager
5. Management interface: NIC 1
6. Hostname (FQDN): `pve-<site>.local`
7. IP / gateway / DNS: from the network plan
8. Install, remove USB, reboot

### 1.4 First Login and Post-Install

From your workstation browser: `https://<PROXMOX_IP>:8006` (user `root`, realm `Linux PAM`).

Open **Shell** on the node and run:

```bash
# Switch to the no-subscription repo (skip if you have a subscription)
# Disable enterprise repos in the web UI: Node → Updates → Repositories,
# or comment out the enterprise entries under /etc/apt/sources.list.d/
# Then add the no-subscription repository for your Proxmox release.

apt update && apt full-upgrade -y
reboot
```

### 1.5 Create the Scan Network Bridge

Node → **System → Network → Create → Linux Bridge**

| Field | Value |
|---|---|
| Name | `vmbr1` |
| Bridge ports | NIC 2 (e.g., `enp2s0`) |
| IPv4 | leave blank (Proxmox host does not need an IP on the scan network) |
| Comment | `scan network` |

Click **Apply Configuration**.

If you only have one NIC, use `vmbr0` for both and rely on VM firewall rules (Phase 4). Document this in the build log.

### 1.6 Upload ISOs

Datacenter → node → **local** storage → **ISO Images → Upload** → upload CentOS Stream 10 and Kali ISOs.

### 1.7 Harden the Host (minimum)

- [ ] Create a non-root admin: Datacenter → Permissions → Users (realm `pve`) and assign `Administrator` role
- [ ] Enable 2FA for admin accounts: Datacenter → Permissions → Two Factor
- [ ] Enable the Proxmox firewall at Datacenter level and allow only port 8006 and 22 from the management subnet
- [ ] Do **not** expose port 8006 to the internet or to the clinic's network beyond the management laptop

**Exit check 1:** Web UI loads at `https://<PROXMOX_IP>:8006`, `vmbr0` and `vmbr1` exist, both ISOs uploaded, host fully updated.

---

## Phase 2: Create the Virtual Machines (Layer 1)

### 2.1 VM Specifications

| Setting | VM 101 `openshield-core` | VM 102 `openshield-scan` |
|---|---|---|
| OS | CentOS Stream 10 | Kali Linux |
| CPU | 2 cores (type `host`) | 2 cores (type `host`) |
| RAM | 12288 MB | 8192 MB |
| Disk | 100 GB, VirtIO SCSI, `discard=on` | 80 GB, VirtIO SCSI, `discard=on` |
| NIC 1 | `vmbr0` (management), VirtIO | `vmbr0` (management), VirtIO |
| NIC 2 | none | `vmbr1` (scan network), VirtIO |
| QEMU Guest Agent | Enabled | Enabled |
| Start at boot | Yes, order 2 | Yes, order 1 |

Kali starts first so the scanner is ready when the core service comes up.

### 2.2 Create VM 101 (CentOS Stream 10)

1. **Create VM** → VM ID `101`, Name `openshield-core`
2. OS: CentOS Stream 10 ISO, type Linux
3. System: Machine `q35`, BIOS `OVMF (UEFI)` with EFI disk, enable QEMU Agent
4. Disk/CPU/Memory/Network: per table above
5. Boot and install:
   - Installation destination: whole disk, automatic partitioning
   - Software selection: **Minimal Install**
   - Network: set hostname `openshield-core`, static IP from network plan
   - Root password: disabled or strong (store in password manager)
   - Create user `osadmin` with **Make this user administrator** checked
6. Reboot, then from the VM console:

```bash
sudo dnf -y update
sudo dnf -y install qemu-guest-agent python3 openssh-server
sudo systemctl enable --now qemu-guest-agent sshd
```

### 2.3 Create VM 102 (Kali)

1. **Create VM** → VM ID `102`, Name `openshield-scan`
2. Same pattern as VM 101, using the Kali ISO and specs from the table, and add NIC 2 on `vmbr1`
3. Installer:
   - Hostname `openshield-scan`
   - Create user `osadmin`
   - Software selection: keep it lean (no desktop needed; select **standard system utilities** and SSH server). The tools are installed later by Ansible.
4. After reboot:

```bash
sudo apt update && sudo apt -y full-upgrade
sudo apt -y install qemu-guest-agent openssh-server python3
sudo systemctl enable --now qemu-guest-agent ssh
```

5. Configure the scan NIC (NIC 2) with a static IP on the target network, or leave it unconfigured until on site. Record the interface name (e.g., `eth1`).

### 2.4 Push Your Workstation SSH Key

From the admin workstation:

```bash
ssh-copy-id osadmin@<CORE_IP>
ssh-copy-id osadmin@<SCAN_IP>
ssh osadmin@<CORE_IP> 'hostname && cat /etc/os-release | head -2'
ssh osadmin@<SCAN_IP> 'hostname && cat /etc/os-release | head -2'
```

### 2.5 Snapshot the Clean Base

Before any configuration, take a snapshot of each VM: VM → **Snapshots → Take Snapshot** → name `base-clean`.

### 2.6 (Optional) Convert to Templates

Once the process is proven, clone each VM and convert the clone to a template (VM → **Convert to template**). Future builds clone from the template instead of reinstalling. A later improvement is defining the VMs in Terraform under `infra/proxmox/` using the `bpg/proxmox` provider.

**Exit check 2:** Both VMs boot, have the right IPs, accept SSH key login from the workstation, and have a `base-clean` snapshot.

---

## Phase 3: Prepare the Ansible Control Laptop

All OS setup and the OpenShield deployment are done by the Ansible playbooks in `infra/ansible/` of the repository. See `infra/ansible/README.md` for full detail.

### 3.1 Repository Layout (Ansible part)

```
openshield-platform/
├── backend/                         ← application source (deployed as-is from the tag)
├── tools/smoke-test.sh              ← used by verify.yml
└── infra/ansible/
    ├── ansible.cfg
    ├── requirements.yml             ← Ansible collections
    ├── vault.example.yml            ← template for secrets
    ├── inventory/hosts.example.ini  ← copy to hosts.ini (git-ignored)
    ├── group_vars/
    │   ├── all/main.yml             ← mgmt subnet, time zone, NTP
    │   ├── all/vault.yml            ← you create and encrypt
    │   ├── core.yml                 ← CentOS settings
    │   └── scan.yml                 ← Kali settings, tool pins
    ├── playbooks/
    │   ├── site.yml                 ← runs everything
    │   ├── common.yml  core.yml  scan.yml  verify.yml
    └── roles/
        ├── common/                  ← both VMs
        ├── openshield_core/         ← CentOS core server
        └── openshield_scanner/      ← Kali scanner node
```

### 3.2 Clone and Check Out a Release Tag

```bash
git clone git@github.com:patricktouch/openshield-platform.git
cd openshield-platform
git fetch --tags
git checkout <RELEASE_TAG>     # e.g., v1.2.0 — the playbook refuses untagged or modified code
```

### 3.3 Install Collections and Create the Inventory

```bash
cd infra/ansible
ansible-galaxy collection install -r requirements.yml -p ./collections
cp inventory/hosts.example.ini inventory/hosts.ini
```

Edit `inventory/hosts.ini`:

```ini
[core]
openshield-core ansible_host=<CORE_IP> ansible_user=osadmin

[scan]
openshield-scan ansible_host=<SCAN_IP> ansible_user=osadmin

[openshield:children]
core
scan
```

Edit site settings:

| File | Set |
|---|---|
| `group_vars/all/main.yml` | `mgmt_subnet`, `common_timezone`, NTP servers |
| `group_vars/core.yml` | `openshield_genai_provider` (`none`, `gemini`, `openai`), dashboard/agent allowed sources |
| `group_vars/scan.yml` | `scan_tool_versions` pins, `scan_nmap_raw_sockets`, allowed commands |

### 3.4 Create the Encrypted Secrets File

```bash
cp vault.example.yml group_vars/all/vault.yml
openssl rand -hex 32                      # paste as vault_windows_agent_token
vi group_vars/all/vault.yml               # set vault_dashboard_password (+ GenAI keys if used)
ansible-vault encrypt group_vars/all/vault.yml
```

Store the vault password in the team password manager. Never commit `vault.yml` unencrypted.

### 3.5 Test Connectivity

```bash
ansible openshield -m ping
```

**Exit check 3:** Repo on a release tag, collections installed, inventory and settings filled in, vault encrypted, `ping` returns `pong` for both hosts.

---

## Phase 4: Run the Playbooks (Layers 2 and 3)

One command builds both VMs, deploys OpenShield, and verifies the result:

```bash
cd infra/ansible
ansible-playbook playbooks/site.yml --ask-vault-pass
```

Optional dry run first: add `--check --diff`.

### 4.1 What `common.yml` Does (both VMs)

- Stops if your admin account has no SSH key installed (prevents lockout)
- Sets hostname, time zone, and chrony NTP
- Applies all updates
- Key-only SSH: no passwords, no root login

### 4.2 What `core.yml` Does (CentOS Stream 10)

- **Release gate:** refuses to deploy unless the laptop's checkout is exactly on a tag with no local changes; writes the tag and commit to `/opt/openshield/RELEASE`
- Installs packages; keeps SELinux enforcing; enables automatic security updates (`dnf-automatic`)
- Creates the `openshield` service account (no login shell)
- Generates the scanner key at `/var/lib/openshield/id_ed25519`
- Copies `backend/` to `/opt/openshield/backend`, builds `/opt/openshield/venv` from `backend/requirements.lock.txt`, runs `pip check`
- Writes `/etc/openshield/openshield.env` from the vault (mode `0600`)
- Installs a hardened systemd unit that binds the app to `127.0.0.1:8443` only
- Puts nginx on port 443 with TLS (self-signed) and a dashboard login, limited to management sources; `/api/agents/windows/report` uses the agent token instead of the login
- firewalld: SSH and HTTPS only from allowed sources
- Confirms `/health` returns healthy and that the app is not listening on all interfaces

The database (`/var/lib/openshield/openshield.db`) is created automatically by the app on first start.

### 4.3 What `scan.yml` Does (Kali)

- Installs Nmap, Nuclei, Nikto, WhatWeb, SSLScan, testssl.sh, DIRB (optionally pinned and held)
- Creates the `osrunner` account and credential folder `/home/osrunner/.openshield/credentials/`
- Authorizes the core server's key **only from the core IP**, with no port forwarding, agent forwarding, or terminal
- Forces every command through `/usr/local/bin/openshield-runner`, which allows only approved tools, blocks chained commands, and logs each request (`journalctl -t openshield-runner`)
- Updates Nuclei templates
- nftables: inbound SSH only from the core server and management sources
- Saves installed tool versions to `infra/ansible/artifacts/openshield-scan-tool-versions.txt` (attach to the build log)

### 4.4 What `verify.yml` Checks

| Check | Pass means |
|---|---|
| V1 | `openshield` service active |
| V2 | `tools/smoke-test.sh` passes |
| V3 | Dashboard 200 over HTTPS with login |
| V4 | Dashboard 401 without login |
| V5 | Core reaches Kali as `osrunner` |
| V6 | All seven tools found on Kali |
| V7 | Kali refuses `cat /etc/passwd` |
| V8 | Kali refuses `nmap --version; id` |

Run it again any time: `ansible-playbook playbooks/verify.yml --ask-vault-pass`.

### 4.5 Register the Scanner in the Dashboard

Browse to `https://<CORE_IP>/`, log in, open **Scanners**, and add:

| Field | Value |
|---|---|
| Name | `kali-01` |
| IP address | `<SCAN_IP>` |
| SSH port | `22` |
| Username | `osrunner` |

Take snapshots named `configured-<VERSION>` of both VMs.

**Exit check 4:** `site.yml` finishes with `failed=0`, V1–V8 pass, scanner registered in the dashboard.

---

## Phase 5: Releases and Upgrades

### 5.1 How a Release Is Made

1. Changes go through a pull request with review and passing checks.
2. A maintainer tags the merged commit on `main`:
   ```bash
   git tag -a v1.2.1 -m "OpenShield v1.2.1"
   git push origin v1.2.1
   ```
3. Building an RPM from source in GitHub Actions is a later step (the repo still marks source-built packaging as open). Until then, the tagged source deployed by `core.yml` is the release.

### 5.2 Upgrading an Existing Appliance

```bash
# 1. Snapshot first (on the Proxmox host)
qm snapshot 101 pre-upgrade-<VERSION>
qm snapshot 102 pre-upgrade-<VERSION>

# 2. Check out the new tag on the control laptop
git fetch --tags && git checkout <NEW_TAG>

# 3. Re-run the playbooks
cd infra/ansible
ansible-playbook playbooks/core.yml --ask-vault-pass
ansible-playbook playbooks/verify.yml --ask-vault-pass
```

Rollback: `qm rollback 101 pre-upgrade-<VERSION>` on the Proxmox host.

**Exit check 5:** `/opt/openshield/RELEASE` shows the new tag and `verify.yml` passes.

---

## Phase 6: Validate the Build

Run all checks and record results in the build log.

| # | Check | Command / Action | Pass criteria |
|---|---|---|---|
| V1 | Service health | `systemctl is-active openshield` | `active` |
| V2 | Dashboard | Browse `https://<CORE_IP>/` from mgmt laptop | HTTP 200, login works |
| V3 | Automated checks | `ansible-playbook playbooks/verify.yml --ask-vault-pass` | V1–V8 of verify.yml pass |
| V4 | Scanner link | Trigger a connectivity check from the dashboard | Kali responds |
| V5 | Nmap scan | Scan one **lab** asset you own | Results appear in dashboard |
| V6 | Nuclei scan | Run a Nuclei scan against a lab asset with a specific host and port | Findings parsed and saved with severity |
| V7 | Scope enforcement | Attempt to scan an IP **not** on the authorized asset list | Request rejected |
| V8 | Reboot recovery | Reboot the Proxmox host | Both VMs and OpenShield start automatically |
| V9 | Backup | Proxmox → Backup → run now for VMs 101 and 102 | Backup completes |

Record each validation with: date, run ID, exact target (`IP:port`), tester name, and result. A result without these details does not count as a pass.

Take final snapshots named `validated-<VERSION>`.

**Exit check 6:** V1–V9 all pass and are logged.

---

## Phase 7: Clinic Demo Readiness

### 7.1 Paperwork Before Arrival (required)

- [ ] Signed **written authorization** from someone at the clinic with authority to approve testing
- [ ] **Scope document**: exact subnets/IPs in scope, explicitly out-of-scope systems (e.g., medical devices, EHR production servers if excluded), allowed tools
- [ ] **Testing window**: date and hours
- [ ] **Clinic point of contact** with phone number, available during testing
- [ ] **Stop condition**: who can halt testing and how
- [ ] **Data handling agreement**: where results are stored, encryption, who can see them, retention and deletion date
- [ ] Confirm whether a Business Associate Agreement (BAA) or similar is needed given possible exposure to protected health information

### 7.2 Prepare the Appliance at Home

- [ ] Deploy the exact validated release tag; **do not pull new code on site**
- [ ] Bring the release RPM, `SHA256SUMS`, and this runbook on an encrypted USB as offline backup
- [ ] Load the clinic's authorized subnets into the OpenShield asset list **before** arriving
- [ ] Reduce scan intensity for the demo (lower Nmap timing such as `-T3`, limit Nuclei rate) to avoid disrupting clinical systems
- [ ] Fresh Proxmox backup of both VMs
- [ ] Encrypted storage for results (encrypted VM disk or encrypted export location)

### 7.3 On-Site Setup

1. Rack/power the appliance; connect management NIC to your laptop or an isolated port
2. Connect the scan NIC to the port the clinic assigns
3. Set Kali's scan NIC IP per clinic instructions
4. Confirm reachability to **one** in-scope host before any scanning
5. Notify the clinic contact before starting, and again when finished

### 7.4 After the Demo

- [ ] Export the report, deliver it to the clinic contact through the agreed secure method
- [ ] Delete or archive clinic data per the data handling agreement
- [ ] Remove the clinic's assets from the authorized list
- [ ] Roll back to the `validated-<VERSION>` snapshot or wipe client data
- [ ] Write a short lessons-learned note and update this runbook via pull request

---

## Phase 8: Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Proxmox web UI unreachable | Wrong IP/bridge or firewall | Check `ip a` and `/etc/network/interfaces` on host console |
| VM has no network | Wrong bridge or NIC model | Confirm `vmbr0`/`vmbr1` assignment, use VirtIO |
| `ansible ping` fails | SSH key not copied or wrong user | Re-run `ssh-copy-id`, check `ansible_user` |
| Vault decrypt fails | Wrong vault password | Retrieve again from password manager |
| `openshield` service fails | Missing config or dependency | `journalctl -u openshield -n 100 --no-pager` |
| Dashboard not loading | Firewall or service bound to loopback only | `sudo ss -tlnp`, check reverse proxy and `firewall-cmd --list-all` |
| Scans hang or fail | Core cannot reach Kali | Run `verify.yml`; on Kali check `journalctl -t openshield-runner` for DENY lines |
| SELinux denials | Policy blocks service action | `sudo ausearch -m avc -ts recent`; fix context, never disable SELinux |
| Nmap `-O` permission error | Raw sockets not enabled | Set `scan_nmap_raw_sockets: true` in `group_vars/scan.yml`, rerun `scan.yml` |
| Playbook stops at release gate | Checkout not on a tag or has changes | `git status`; `git checkout <tag>` |

---

## Appendix A: Build Log Template

Save as `docs/deploy/build-logs/<YYYY-MM-DD>-<site-or-device>.md`. No secrets.

```markdown
# Build Log: <device name>

| Field | Value |
|---|---|
| Date | |
| Builder | |
| Hardware (CPU/RAM/disk/NICs) | |
| Proxmox version | |
| CentOS Stream 10 ISO + SHA256 | |
| Kali ISO + SHA256 | |
| OpenShield release tag | |
| Repo commit SHA | |
| Proxmox host IP | |
| Core IP | |
| Scan mgmt IP / scan NIC | |

## Phase results
| Phase | Pass/Fail | Notes |
|---|---|---|
| 0 Prerequisites | | |
| 1 Proxmox | | |
| 2 VMs | | |
| 3 Repo | | |
| 4 OS config | | |
| 5 Deploy | | |
| 6 Validate (V1–V9) | | |

## Deviations from the runbook
-

## Issues opened
-
```

## Appendix B: Quick Command Reference

```bash
# Proxmox host
qm list                              # list VMs
qm start 101 / qm shutdown 101       # start / stop VM
qm snapshot 101 <name>               # snapshot
qm rollback 101 <name>               # roll back
vzdump 101 102 --mode snapshot       # backup

# Ansible (from infra/ansible)
ansible openshield -m ping
ansible-playbook playbooks/site.yml --ask-vault-pass      # full build
ansible-playbook playbooks/core.yml --ask-vault-pass      # app update only
ansible-playbook playbooks/verify.yml --ask-vault-pass    # checks only
ansible-playbook playbooks/site.yml --ask-vault-pass --check --diff  # dry run

# Kali scanner
journalctl -t openshield-runner -n 50   # allowed/denied scanner commands

# Core server
systemctl status openshield
journalctl -u openshield -f
rpm -q openshield-server
```

## Appendix C: Team Rules

1. Always deploy from a **release tag**, never from an untested branch.
2. Every change to code, playbooks, or this runbook goes through a **pull request**.
3. **No secrets in Git.** Use Ansible Vault and the password manager.
4. **No scanning without written authorization** and a defined scope.
5. **Snapshot before every change** to a working appliance.
6. If reality differs from the runbook, **fix the runbook**.
