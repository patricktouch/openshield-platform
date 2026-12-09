# OpenShield Ansible Deployment

Builds an OpenShield appliance on two Proxmox VMs:

| Inventory group | VM | OS | Role |
|---|---|---|---|
| `core` | `openshield-core` | CentOS Stream 10 | Front end + back end, SQLite, HTTPS proxy |
| `scan` | `openshield-scan` | Kali Linux | Nmap, Nuclei, Nikto, WhatWeb, SSLScan, testssl.sh, DIRB |

The playbooks start **after** Phase 2 of the deployment runbook: both VMs are
installed, have static IPs, and accept your SSH key as the admin user.

## What the playbooks do

| Playbook | Hosts | Does |
|---|---|---|
| `common.yml` | both | Lockout guard, hostname, time zone, chrony, full updates, key-only SSH |
| `core.yml` | core | Release gate, packages, SELinux enforcing, `openshield` service account, scanner SSH key, backend copy, venv from `requirements.lock.txt`, env file from Vault, hardened systemd unit on `127.0.0.1:8443`, nginx HTTPS + login, firewalld, health check |
| `scan.yml` | scan | Scan tools (optionally pinned), `osrunner` account, core key authorized **only from the core IP** and forced through a command allowlist, Nuclei templates, nftables, tool-version record |
| `verify.yml` | core | V1–V8 end-to-end checks (see below) |
| `site.yml` | all | Runs all of the above in order |

## Design notes

- **GitHub is the source.** The code deployed is the code checked out on your
  laptop. `core.yml` refuses to run unless the checkout is exactly on a tag
  with no local changes (`openshield_allow_untagged: true` overrides for lab use).
  The deployed tag and commit are written to `/opt/openshield/RELEASE`.
- **Loopback app, HTTPS front door.** Uvicorn binds to `127.0.0.1:8443` only
  (per `docs/deployment/systemd-runtime.md`). nginx terminates TLS on 443,
  allows only management sources, and requires a login because the app has no
  authentication yet (KNOWN_ISSUES OS-004). `/api/agents/windows/report` skips
  the login because agents use their own bearer token.
- **Least-privilege scanner.** The core key can log in to Kali only from the
  core IP, with no port forwarding, no agent forwarding, and no terminal. Every
  command goes through `/usr/local/bin/openshield-runner`, which allows only
  the tools in `scan_allowed_commands`, runs them without a shell (so `;`, `|`,
  `&&` cannot chain commands), and logs each request
  (`journalctl -t openshield-runner`).
- **Secrets stay out of Git.** Dashboard password, Windows agent token, and
  GenAI keys live in an Ansible Vault file.

## First-time setup (control laptop)

```bash
cd infra/ansible

# 1. Collections
ansible-galaxy collection install -r requirements.yml -p ./collections

# 2. Inventory (git-ignored)
cp inventory/hosts.example.ini inventory/hosts.ini
vi inventory/hosts.ini           # set the two VM IPs and admin user

# 3. Site settings
vi group_vars/all/main.yml       # mgmt_subnet, time zone, NTP
vi group_vars/core.yml           # GenAI provider, allowed sources
vi group_vars/scan.yml           # tool pins, nmap raw sockets

# 4. Secrets (encrypted; safe to commit only after encryption)
cp vault.example.yml group_vars/all/vault.yml
openssl rand -hex 32             # use for vault_windows_agent_token
vi group_vars/all/vault.yml
ansible-vault encrypt group_vars/all/vault.yml

# 5. Connectivity
ansible openshield -m ping
```

## Deploy

```bash
git fetch --tags
git checkout v1.2.0              # always deploy a tag
cd infra/ansible

ansible-playbook playbooks/site.yml --ask-vault-pass

# Dry run first if you want to see changes:
ansible-playbook playbooks/site.yml --ask-vault-pass --check --diff
```

Rerun any time; the playbooks are idempotent. To update only the app after
tagging a new release: `ansible-playbook playbooks/core.yml --ask-vault-pass`.

## Verify (`verify.yml`)

| Check | Pass means |
|---|---|
| V1 | `openshield` service is active |
| V2 | `tools/smoke-test.sh` passes (loopback listener, `/health`, dashboard 200) |
| V3 | Dashboard returns 200 over HTTPS with the login |
| V4 | Dashboard returns 401 without the login |
| V5 | Core reaches Kali as `osrunner` with the service key |
| V6 | All seven tools are found on Kali |
| V7 | Kali refuses a non-approved command (`cat /etc/passwd`) |
| V8 | Kali refuses a chained command (`nmap --version; id`) |

Real scans against an authorized lab asset, out-of-scope rejection, and
reboot recovery are still manual (runbook Phase 6, V5–V9).

## After the playbook: register the scanner in OpenShield

In the dashboard, open **Scanners** and add:

| Field | Value |
|---|---|
| Name | `kali-01` |
| IP address | the Kali management IP |
| SSH port | `22` |
| Username | `osrunner` |

Credential files for authenticated scans go on Kali under
`/home/osrunner/.openshield/credentials/` (mode `0600`, owner `osrunner`).

## Known limits

- The app still uses Paramiko `AutoAddPolicy` and nested
  `StrictHostKeyChecking=no` (KNOWN_ISSUES OS-006), so host keys are not
  pinned by the app.
- Allowing `ssh` in the runner allowlist is required for credentialed Linux
  checks, which means the runner can SSH onward to any host it has a key for.
  Remove `ssh` from `scan_allowed_commands` if you are not using those checks.
- Kali is a rolling distribution. Pin versions in `scan_tool_versions` before a
  client engagement, and keep the `artifacts/*-tool-versions.txt` file with the
  build log.
- The TLS certificate is self-signed. Browsers will warn; replace it for
  production.
- `dnf-automatic` applies security updates on CentOS. Kali is **not**
  auto-updated, to keep tool versions stable.
- These playbooks have passed syntax checks and `ansible-lint` (production
  profile) but must be run against a lab build before a clinic visit.

## Files

```
infra/ansible/
├── ansible.cfg
├── requirements.yml
├── vault.example.yml
├── inventory/hosts.example.ini
├── group_vars/
│   ├── all/main.yml
│   ├── all/vault.yml        # you create + encrypt
│   ├── core.yml
│   └── scan.yml
├── playbooks/
│   ├── site.yml  common.yml  core.yml  scan.yml  verify.yml
└── roles/
    ├── common/              # baseline for both VMs
    ├── openshield_core/     # CentOS core server
    └── openshield_scanner/  # Kali scanner node
```
