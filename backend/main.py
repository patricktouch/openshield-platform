#from fastapi import FastAPI, Request, Form
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi import Body 
from fastapi import Header
from google import genai

import json
import os
import shlex
import sqlite3
import xml.etree.ElementTree as ET

import paramiko


# ============================================================
# 1. APPLICATION CONFIGURATION
# ============================================================

app = FastAPI(title="OpenShield")

DB_PATH = "/var/lib/openshield/openshield.db"
SSH_PRIVATE_KEY = "/var/lib/openshield/id_ed25519"

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")


# ============================================================
# 2. DATABASE HELPERS AND SCHEMA
# ============================================================

def get_db():
    """Open the OpenShield SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all OpenShield tables if they do not already exist."""
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS assets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            target TEXT NOT NULL UNIQUE,
            status TEXT NOT NULL DEFAULT 'Authorized',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS scanners (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            ip_address TEXT NOT NULL UNIQUE,
            ssh_port INTEGER NOT NULL DEFAULT 22,
            username TEXT NOT NULL,
            hostname TEXT,
            status TEXT NOT NULL DEFAULT 'Unknown',
            last_checked TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS scans (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            asset_id INTEGER NOT NULL,
            scanner_id INTEGER NOT NULL,
            profile TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            started_at TIMESTAMP,
            completed_at TIMESTAMP,
            FOREIGN KEY (asset_id) REFERENCES assets(id),
            FOREIGN KEY (scanner_id) REFERENCES scanners(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS scan_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_id INTEGER NOT NULL,
            tool TEXT NOT NULL,
            command TEXT,
            raw_output TEXT,
            exit_code INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (scan_id) REFERENCES scans(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS discovered_services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_id INTEGER NOT NULL,
            asset_id INTEGER NOT NULL,
            port INTEGER NOT NULL,
            protocol TEXT,
            state TEXT,
            service TEXT,
            product TEXT,
            version TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (scan_id) REFERENCES scans(id),
            FOREIGN KEY (asset_id) REFERENCES assets(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS findings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_id INTEGER NOT NULL,
            asset_id INTEGER NOT NULL,
            tool TEXT NOT NULL,
            template_id TEXT,
            title TEXT NOT NULL,
            severity TEXT,
            matched_at TEXT,
            description TEXT,
            reference TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (scan_id) REFERENCES scans(id),
            FOREIGN KEY (asset_id) REFERENCES assets(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS authentication_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            asset_id INTEGER NOT NULL,
            auth_type TEXT NOT NULL,
            secret_file TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Enabled',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (asset_id) REFERENCES assets(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS credential_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            asset_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            auth_type TEXT NOT NULL DEFAULT 'ssh_key',
            secret_file TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Enabled',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (asset_id) REFERENCES assets(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS compliance_assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_id INTEGER,
            asset_id INTEGER,
            framework TEXT,
            benchmark TEXT,
            benchmark_level TEXT,
            assessment_scope TEXT,
            total_checks INTEGER,
            passed_checks INTEGER,
            failed_checks INTEGER,
            not_applicable_checks INTEGER,
            error_checks INTEGER,
            score REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (scan_id) REFERENCES scans(id),
            FOREIGN KEY (asset_id) REFERENCES assets(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS compliance_results (
            assessment_id INTEGER,
            control_id TEXT,
            title TEXT,
            status TEXT,
            severity TEXT,
            evidence TEXT,
            remediation TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (assessment_id)
                REFERENCES compliance_assessments(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS windows_agent_reports (
            hostname TEXT,
            ip_address TEXT,
            agent_version TEXT,
            os_caption TEXT,
            os_version TEXT,
            os_build TEXT,
            raw_json TEXT,
            collected_at TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


@app.on_event("startup")
def startup():
    init_db()


# ============================================================
# 3. COMMON DATABASE QUERIES
# ============================================================

def get_registered_scanners():
    conn = get_db()
    scanners = conn.execute("""
        SELECT
            id,
            name,
            ip_address,
            ssh_port,
            username,
            hostname,
            status,
            last_checked
        FROM scanners
        ORDER BY id DESC
    """).fetchall()
    conn.close()
    return scanners


def get_scan_page_data():
    """Load everything required by scans.html."""
    conn = get_db()

    assets = conn.execute("""
        SELECT id, name, target
        FROM assets
        WHERE status = 'Authorized'
        ORDER BY name
    """).fetchall()

    scanners = conn.execute("""
        SELECT id, name, ip_address, status
        FROM scanners
        WHERE status = 'Online'
        ORDER BY name
    """).fetchall()

    scans = conn.execute("""
        SELECT
            scans.id,
            assets.name AS asset_name,
            assets.target,
            scanners.name AS scanner_name,
            scans.profile,
            scans.status,
            scans.started_at,
            scans.completed_at
        FROM scans
        JOIN assets ON scans.asset_id = assets.id
        JOIN scanners ON scans.scanner_id = scanners.id
        ORDER BY scans.id DESC
        LIMIT 20
    """).fetchall()

    services = conn.execute("""
        SELECT
            discovered_services.scan_id,
            discovered_services.port,
            discovered_services.protocol,
            discovered_services.state,
            discovered_services.service,
            discovered_services.product,
            discovered_services.version,
            assets.name AS asset_name,
            assets.target
        FROM discovered_services
        JOIN assets ON discovered_services.asset_id = assets.id
        ORDER BY discovered_services.id DESC
        LIMIT 100
    """).fetchall()

    auth_profiles = conn.execute("""
        SELECT
            authentication_profiles.id,
            authentication_profiles.name,
            authentication_profiles.asset_id,
            authentication_profiles.auth_type,
            authentication_profiles.secret_file,
            authentication_profiles.status,
            assets.name AS asset_name,
            assets.target
        FROM authentication_profiles
        JOIN assets
            ON authentication_profiles.asset_id = assets.id
        WHERE authentication_profiles.status = 'Enabled'
        ORDER BY authentication_profiles.name
    """).fetchall()

    credential_profiles = conn.execute("""
        SELECT
            credential_profiles.id,
            credential_profiles.name,
            credential_profiles.asset_id,
            credential_profiles.username,
            credential_profiles.auth_type,
            credential_profiles.secret_file,
            credential_profiles.status,
            assets.name AS asset_name,
            assets.target
        FROM credential_profiles
        JOIN assets
            ON credential_profiles.asset_id = assets.id
        WHERE credential_profiles.status = 'Enabled'
        ORDER BY credential_profiles.name
    """).fetchall()

    conn.close()

    return {
        "assets": assets,
        "scanners": scanners,
        "scans": scans,
        "services": services,
        "auth_profiles": auth_profiles,
        "credential_profiles": credential_profiles,
    }


def render_scans_page(request, message=None, status=None, scan_output=None):
    """Render scans.html with fresh database-backed page data."""
    page_data = get_scan_page_data()
    return templates.TemplateResponse(
        request=request,
        name="scans.html",
        context={
            **page_data,
            "message": message,
            "status": status,
            "scan_output": scan_output,
        },
    )


# ============================================================
# 4. SCAN RESULT PARSERS
# ============================================================

def store_nmap_services(conn, scan_id, asset_id, xml_output):
    """Parse Nmap XML and persist open ports/services."""
    root = ET.fromstring(xml_output)

    for host in root.findall("host"):
        for port_element in host.findall("./ports/port"):
            port_id = int(port_element.get("portid"))
            protocol = port_element.get("protocol", "")

            state_element = port_element.find("state")
            service_element = port_element.find("service")

            state = (
                state_element.get("state", "")
                if state_element is not None
                else ""
            )
            service_name = (
                service_element.get("name", "")
                if service_element is not None
                else ""
            )
            product = (
                service_element.get("product", "")
                if service_element is not None
                else ""
            )
            version = (
                service_element.get("version", "")
                if service_element is not None
                else ""
            )

            if state == "open":
                conn.execute(
                    """
                    INSERT INTO discovered_services (
                        scan_id,
                        asset_id,
                        port,
                        protocol,
                        state,
                        service,
                        product,
                        version
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        scan_id,
                        asset_id,
                        port_id,
                        protocol,
                        state,
                        service_name,
                        product,
                        version,
                    ),
                )


def store_nuclei_findings(conn, scan_id, asset_id, jsonl_output):
    """Parse Nuclei JSONL and persist normalized vulnerability findings."""
    for line in jsonl_output.splitlines():
        line = line.strip()

        if not line:
            continue

        try:
            finding = json.loads(line)
        except json.JSONDecodeError:
            # Ignore Nuclei banner/status lines that are not JSON.
            continue

        info = finding.get("info", {})
        template_id = finding.get("template-id", "")
        title = info.get("name", template_id or "Nuclei Finding")
        severity = info.get("severity", "unknown")
        matched_at = finding.get("matched-at", "")
        description = info.get("description", "")

        references = info.get("reference", [])
        if isinstance(references, list):
            reference = ", ".join(str(item) for item in references)
        else:
            reference = str(references)

        conn.execute(
            """
            INSERT INTO findings (
                scan_id,
                asset_id,
                tool,
                template_id,
                title,
                severity,
                matched_at,
                description,
                reference
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                asset_id,
                "nuclei",
                template_id,
                title,
                severity,
                matched_at,
                description,
                reference,
            ),
        )


def store_linux_security_update_finding(
    conn,
    scan_id,
    asset_id,
    scan_output,
):
    """
    Create one normalized finding when Ubuntu reports pending security updates.

    Severity is an OpenShield policy severity, not a CVSS score.
    """
    marker = "=== SECURITY UPDATES ==="

    if marker not in scan_output:
        return

    security_section = scan_output.split(marker, 1)[1].strip()

    if not security_section:
        return

    update_lines = [
        line.strip()
        for line in security_section.splitlines()
        if line.strip().startswith("Inst ")
        and "security" in line.lower()
    ]

    if not update_lines:
        return

    package_names = []

    for line in update_lines:
        parts = line.split()
        if len(parts) >= 2:
            package_names.append(parts[1])

    package_list = ", ".join(package_names)

    high_risk_packages = {
        "linux-generic",
        "linux-generic-hwe-24.04",
        "linux-generic-hwe-26.04",
        "linux-image-generic",
        "linux-image-generic-hwe-26.04",
        "linux-libc-dev",
        "linux-perf",
        "linux-tools-common",
        "bpftool",
    }

    severity = (
        "high"
        if any(package in high_risk_packages for package in package_names)
        else "medium"
    )

    description = (
        f"{len(update_lines)} Ubuntu security updates are pending. "
        f"Affected packages: {package_list}."
    )

    evidence = "\n".join(update_lines)

    conn.execute(
        """
        INSERT INTO findings (
            scan_id,
            asset_id,
            tool,
            template_id,
            title,
            severity,
            matched_at,
            description,
            reference
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            scan_id,
            asset_id,
            "ssh-credentialed-audit",
            "ubuntu-pending-security-updates",
            "Pending Ubuntu Security Updates",
            severity,
            "",
            description + "\n\nEvidence:\n" + evidence,
            "Ubuntu package security repositories",
        ),
    )


# ============================================================
# 5. DASHBOARD AND HEALTH
# ============================================================

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request):
    """Display security posture using live findings data."""
    conn = get_db()

    counts = conn.execute("""
        SELECT
            SUM(
                CASE WHEN LOWER(severity) = 'critical'
                THEN 1 ELSE 0 END
            ) AS critical,
            SUM(
                CASE WHEN LOWER(severity) = 'high'
                THEN 1 ELSE 0 END
            ) AS high,
            SUM(
                CASE WHEN LOWER(severity) = 'medium'
                THEN 1 ELSE 0 END
            ) AS medium,
            SUM(
                CASE WHEN LOWER(severity) = 'low'
                THEN 1 ELSE 0 END
            ) AS low
        FROM findings
    """).fetchone()

    conn.close()

    critical = counts["critical"] or 0
    high = counts["high"] or 0
    medium = counts["medium"] or 0
    low = counts["low"] or 0

    penalty = (
        critical * 20
        + high * 10
        + medium * 5
        + low
    )
    security_score = max(0, 100 - penalty)

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "security_score": security_score,
            "critical": critical,
            "high": high,
            "medium": medium,
            "low": low,
        },
    )


@app.get("/health")
def health():
    return {"status": "healthy"}


# ============================================================
# 6. KALI SCANNER MANAGEMENT
# ============================================================

@app.get("/scanners", response_class=HTMLResponse)
def scanners_page(request: Request):
    scanners = get_registered_scanners()

    return templates.TemplateResponse(
        request=request,
        name="scanners.html",
        context={
            "message": None,
            "status": None,
            "scanner_name": "",
            "ip_address": "",
            "ssh_port": 22,
            "username": "openshield-scanner",
            "tools": [],
            "scanners": scanners,
        },
    )


@app.post("/scanners", response_class=HTMLResponse)
def test_scanner(
    request: Request,
    scanner_name: str = Form(...),
    ip_address: str = Form(...),
    ssh_port: int = Form(22),
    username: str = Form(...),
):
    client = None
    tools = []

    approved_tools = {
        "Nmap": "nmap",
        "Nuclei": "nuclei",
        "Nikto": "nikto",
        "WhatWeb": "whatweb",
        "SSLScan": "sslscan",
        "testssl.sh": "testssl.sh",
    }

    try:
        client = paramiko.SSHClient()

        # TODO: Replace AutoAddPolicy with strict host-key verification.
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        client.connect(
            hostname=ip_address,
            port=ssh_port,
            username=username,
            key_filename=SSH_PRIVATE_KEY,
            timeout=5,
        )

        _, stdout, _ = client.exec_command("hostname")
        hostname = stdout.read().decode().strip()

        conn = get_db()
        conn.execute(
            """
            INSERT INTO scanners (
                name,
                ip_address,
                ssh_port,
                username,
                hostname,
                status,
                last_checked
            )
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(ip_address)
            DO UPDATE SET
                name = excluded.name,
                ssh_port = excluded.ssh_port,
                username = excluded.username,
                hostname = excluded.hostname,
                status = excluded.status,
                last_checked = CURRENT_TIMESTAMP
            """,
            (
                scanner_name,
                ip_address,
                ssh_port,
                username,
                hostname,
                "Online",
            ),
        )
        conn.commit()
        conn.close()

        for display_name, tool_command in approved_tools.items():
            _, stdout, _ = client.exec_command(
                f"command -v {shlex.quote(tool_command)}"
            )
            path = stdout.read().decode().strip()

            tools.append(
                {
                    "name": display_name,
                    "command": tool_command,
                    "status": "available" if path else "missing",
                    "path": path,
                }
            )

        message = (
            f"Connected successfully to {hostname} "
            f"({ip_address}:{ssh_port})"
        )
        status = "success"

    except Exception as exc:
        message = f"Connection failed: {str(exc)}"
        status = "error"

    finally:
        if client:
            client.close()

    scanners = get_registered_scanners()

    return templates.TemplateResponse(
        request=request,
        name="scanners.html",
        context={
            "message": message,
            "status": status,
            "scanner_name": scanner_name,
            "ip_address": ip_address,
            "ssh_port": ssh_port,
            "username": username,
            "tools": tools,
            "scanners": scanners,
        },
    )


# ============================================================
# 7. ASSET MANAGEMENT
# ============================================================

@app.get("/assets", response_class=HTMLResponse)
def assets_page(request: Request):
    conn = get_db()

    assets = conn.execute("""
        SELECT id, name, type, target, status
        FROM assets
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="assets.html",
        context={
            "assets": assets,
            "message": None,
            "status": None,
        },
    )


@app.post("/assets", response_class=HTMLResponse)
def add_asset(
    request: Request,
    asset_name: str = Form(...),
    asset_type: str = Form(...),
    target: str = Form(...),
    authorized: str = Form(...),
):
    if authorized != "yes":
        message = "Asset must be explicitly authorized before it can be added."
        status = "error"
    else:
        conn = None

        try:
            conn = get_db()
            conn.execute(
                """
                INSERT INTO assets (name, type, target, status)
                VALUES (?, ?, ?, ?)
                """,
                (
                    asset_name,
                    asset_type,
                    target,
                    "Authorized",
                ),
            )
            conn.commit()

            message = f"Asset {asset_name} added successfully."
            status = "success"

        except sqlite3.IntegrityError:
            message = f"Asset {target} already exists."
            status = "error"

        finally:
            if conn:
                conn.close()

    conn = get_db()

    assets = conn.execute("""
        SELECT id, name, type, target, status
        FROM assets
        ORDER BY id DESC
    """).fetchall()

    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="assets.html",
        context={
            "assets": assets,
            "message": message,
            "status": status,
        },
    )

############################### AI GUIDED HTML ##############


@app.get("/tools/guided-assessment", response_class=HTMLResponse)
async def guided_assessment_page(request: Request):

    conn = get_db()

    try:
        assets = conn.execute(
            """
            SELECT
                id,
                name,
                type,
                target,
                status
            FROM assets
            WHERE status = 'Authorized'
            ORDER BY name
            """
        ).fetchall()

        return templates.TemplateResponse(
            request=request,
            name="tools/guided_assessment.html",
            context={
                "assets": assets,
            },
        )

    finally:
        conn.close()
####################################AI GUIDED HTML END####

# ============================================================
# 7.5 TOOL PAGES
# ============================================================
# Dedicated pages for individual Kali security tools.
#
# Future additions:
#   - Nuclei
#   - Nikto
#   - WhatWeb
#   - SSLScan
#   - testssl.sh
#   - DNS tools
# ============================================================


@app.get("/tools/nmap", response_class=HTMLResponse)
def nmap_tool_page(request: Request):
    """Display the dedicated Nmap assessment page."""

    conn = get_db()

    assets = conn.execute(
        """
        SELECT id, name, target
        FROM assets
        WHERE status = 'Authorized'
        ORDER BY name
        """
    ).fetchall()

    scanners = conn.execute(
        """
        SELECT id, name, ip_address
        FROM scanners
        WHERE status = 'Online'
        ORDER BY name
        """
    ).fetchall()

    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="tools/nmap.html",
        context={
            "assets": assets,
            "scanners": scanners,
        },
    )



@app.get("/tools/nuclei", response_class=HTMLResponse)
def nuclei_tool_page(request: Request):
    """Display the dedicated Nuclei vulnerability-assessment page."""

    conn = get_db()

    assets = conn.execute(
        """
        SELECT id, name, target
        FROM assets
        WHERE status = 'Authorized'
        ORDER BY name
        """
    ).fetchall()

    scanners = conn.execute(
        """
        SELECT id, name, ip_address
        FROM scanners
        WHERE status = 'Online'
        ORDER BY name
        """
    ).fetchall()

    auth_profiles = conn.execute(
        """
        SELECT
            authentication_profiles.id,
            authentication_profiles.name,
            authentication_profiles.asset_id,
            authentication_profiles.auth_type,
            assets.name AS asset_name,
            assets.target
        FROM authentication_profiles
        JOIN assets
            ON authentication_profiles.asset_id = assets.id
        WHERE authentication_profiles.status = 'Enabled'
        ORDER BY authentication_profiles.name
        """
    ).fetchall()

    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="tools/nuclei.html",
        context={
            "assets": assets,
            "scanners": scanners,
            "auth_profiles": auth_profiles,
        },
    )

@app.get("/tools/dirb", response_class=HTMLResponse)
def dirb_tool_page(request: Request):
    """Display the dedicated DIRB web content discovery page."""

    conn = get_db()

    assets = conn.execute(
        """
        SELECT id, name, target
        FROM assets
        WHERE status = 'Authorized'
        ORDER BY name
        """
    ).fetchall()

    scanners = conn.execute(
        """
        SELECT id, name, ip_address
        FROM scanners
        WHERE status = 'Online'
        ORDER BY name
        """
    ).fetchall()

    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="tools/dirb.html",
        context={
            "assets": assets,
            "scanners": scanners,
        },
    )

@app.get("/tools/whatweb", response_class=HTMLResponse)
def whatweb_tool_page(request: Request):
    conn = get_db()

    assets = conn.execute(
        """
        SELECT id, name, target
        FROM assets
        WHERE status = 'Authorized'
        ORDER BY name
        """
    ).fetchall()

    scanners = conn.execute(
        """
        SELECT id, name, ip_address
        FROM scanners
        WHERE status = 'Online'
        ORDER BY name
        """
    ).fetchall()

    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="tools/whatweb.html",
        context={
            "assets": assets,
            "scanners": scanners,
        },
    )



# ============================================================
# CIS LINUX BENCHMARK - TOOL PAGE
# ============================================================

##################Scanning for CIS start############

def run_cis_aligned_linux_checks(
    kali_ssh,
    target_ip,
    username,
    private_key_path,
):
    """
    Run a small set of CIS-aligned Linux configuration checks.

    OpenShield -> Kali -> SSH -> Linux target

    Returns a list of dictionaries containing:
        control_id
        title
        status
        severity
        evidence
        remediation
    """

    results = []

    def run_remote(command):
        ssh_command = (
            f"ssh "
            f"-i {shlex.quote(private_key_path)} "
            f"-o BatchMode=yes "
            f"-o ConnectTimeout=10 "
            f"-o StrictHostKeyChecking=no "
            f"{shlex.quote(username)}@{shlex.quote(target_ip)} "
            f"{shlex.quote(command)}"
        )

        stdin, stdout, stderr = kali_ssh.exec_command(
            ssh_command,
            timeout=30,
        )

        output = stdout.read().decode(
            "utf-8",
            errors="replace",
        ).strip()

        error = stderr.read().decode(
            "utf-8",
            errors="replace",
        ).strip()

        exit_code = stdout.channel.recv_exit_status()

        return exit_code, output, error

    # ---------------------------------------------------------
    # SSH-001 - Root SSH login
    # ---------------------------------------------------------

    command = """
value=$(
    sudo -n sshd -T 2>/dev/null |
    awk '$1 == "permitrootlogin" {print $2; exit}'
)

if [ -z "$value" ]; then
    value=$(
        grep -RhiE '^[[:space:]]*PermitRootLogin[[:space:]]+' \
        /etc/ssh/sshd_config \
        /etc/ssh/sshd_config.d/*.conf \
        2>/dev/null |
        tail -1 |
        awk '{print tolower($2)}'
    )
fi

if [ -z "$value" ]; then
    echo "unknown"
else
    echo "$value"
fi
"""

    code, output, error = run_remote(command)
    value = output.strip().lower()

    if code != 0:
        status = "ERROR"
    elif value in ("no", "prohibit-password", "without-password"):
        status = "PASS"
    elif value == "unknown":
        status = "ERROR"
    else:
        status = "FAIL"

    results.append({
        "control_id": "SSH-001",
        "title": "SSH root login is restricted",
        "status": status,
        "severity": "High",
        "evidence": f"PermitRootLogin={value or error}",
        "remediation": (
            "Configure PermitRootLogin no, or an approved restrictive "
            "setting, and reload the SSH service."
        ),
    })

    # ---------------------------------------------------------
    # SSH-002 - Empty passwords
    # ---------------------------------------------------------

    command = """
value=$(
    sudo -n sshd -T 2>/dev/null |
    awk '$1 == "permitemptypasswords" {print $2; exit}'
)

if [ -z "$value" ]; then
    value=$(
        grep -RhiE '^[[:space:]]*PermitEmptyPasswords[[:space:]]+' \
        /etc/ssh/sshd_config \
        /etc/ssh/sshd_config.d/*.conf \
        2>/dev/null |
        tail -1 |
        awk '{print tolower($2)}'
    )
fi

if [ -z "$value" ]; then
    echo "default-no"
else
    echo "$value"
fi
"""

    code, output, error = run_remote(command)
    value = output.strip().lower()

    if code != 0:
        status = "ERROR"
    elif value in ("no", "default-no"):
        status = "PASS"
    else:
        status = "FAIL"

    results.append({
        "control_id": "SSH-002",
        "title": "SSH empty passwords are disabled",
        "status": status,
        "severity": "High",
        "evidence": f"PermitEmptyPasswords={value or error}",
        "remediation": (
            "Set PermitEmptyPasswords no in the SSH server "
            "configuration and reload sshd."
        ),
    })

    # ---------------------------------------------------------
    # NET-001 - IPv4 forwarding
    # ---------------------------------------------------------

    code, output, error = run_remote(
        "sysctl -n net.ipv4.ip_forward 2>/dev/null"
    )

    value = output.strip()

    if code != 0:
        status = "ERROR"
    elif value == "0":
        status = "PASS"
    elif value == "1":
        status = "FAIL"
    else:
        status = "ERROR"

    results.append({
        "control_id": "NET-001",
        "title": "IPv4 forwarding is disabled",
        "status": status,
        "severity": "Medium",
        "evidence": (
            f"net.ipv4.ip_forward={value or error}"
        ),
        "remediation": (
            "Disable IPv4 forwarding unless the system is "
            "intentionally operating as a router."
        ),
    })

    # ---------------------------------------------------------
    # FS-001 - /etc/passwd permissions
    # ---------------------------------------------------------

    code, output, error = run_remote(
        "stat -Lc '%a %U %G' /etc/passwd 2>/dev/null"
    )

    value = output.strip()
    fields = value.split()

    passwd_ok = False

    if len(fields) == 3:
        mode, owner, group = fields

        passwd_ok = (
            mode in ("644", "600")
            and owner == "root"
            and group == "root"
        )

    if code != 0:
        status = "ERROR"
    elif passwd_ok:
        status = "PASS"
    else:
        status = "FAIL"

    results.append({
        "control_id": "FS-001",
        "title": "/etc/passwd permissions are restricted",
        "status": status,
        "severity": "Medium",
        "evidence": (
            f"/etc/passwd: {value or error}"
        ),
        "remediation": (
            "Ensure /etc/passwd is owned by root:root and "
            "is not writable by group or other users."
        ),
    })

    # ---------------------------------------------------------
    # FS-002 - /etc/shadow permissions
    # ---------------------------------------------------------

    code, output, error = run_remote(
        "stat -Lc '%a %U %G' /etc/shadow 2>/dev/null"
    )

    value = output.strip()
    fields = value.split()

    shadow_ok = False

    if len(fields) == 3:
        mode, owner, group = fields

        shadow_ok = (
            mode in ("600", "640")
            and owner == "root"
            and group in ("root", "shadow")
        )

    if code != 0:
        status = "ERROR"
    elif shadow_ok:
        status = "PASS"
    else:
        status = "FAIL"

    results.append({
        "control_id": "FS-002",
        "title": "/etc/shadow permissions are restricted",
        "status": status,
        "severity": "High",
        "evidence": (
            f"/etc/shadow: {value or error}"
        ),
        "remediation": (
            "Restrict /etc/shadow permissions and ensure it "
            "is owned by root with an approved root or shadow group."
        ),
    })

    return results


####################Scanning for CIS end##############




@app.get("/tools/cis-linux", response_class=HTMLResponse)
def cis_linux_tool_page(request: Request):
    """Display the CIS Linux Benchmark Assessment page."""

    conn = get_db()

    try:
        # ----------------------------------------------------
        # Authorized assets
        # ----------------------------------------------------
        assets = conn.execute(
            """
            SELECT id, name, target
            FROM assets
            WHERE status = 'Authorized'
            ORDER BY name
            """
        ).fetchall()

        # ----------------------------------------------------
        # Online Kali scanners
        # ----------------------------------------------------
        scanners = conn.execute(
            """
            SELECT id, name, ip_address
            FROM scanners
            WHERE status = 'Online'
            ORDER BY name
            """
        ).fetchall()

        # ----------------------------------------------------
        # Enabled credential profiles
        # ----------------------------------------------------
        credential_profiles = conn.execute(
            """
            SELECT
                id,
                name,
                username,
                asset_id,
                auth_type
            FROM credential_profiles
            WHERE status = 'Enabled'
            ORDER BY name
            """
        ).fetchall()

    finally:
        conn.close()

    return templates.TemplateResponse(
        request=request,
        name="tools/cis_linux.html",
        context={
            "assets": assets,
            "scanners": scanners,
            "credential_profiles": credential_profiles,
        },
    )


###################################7.6 Section Executive Report#############################
@app.get("/reports/executive", response_class=HTMLResponse)
def executive_report(request: Request):
    """Executive-level security posture report."""

    conn = get_db()

    # --------------------------------------------------------
    # Asset count
    # --------------------------------------------------------
    asset_count = conn.execute(
        """
        SELECT COUNT(*)
        FROM assets
        WHERE status = 'Authorized'
        """
    ).fetchone()[0]

    # --------------------------------------------------------
    # Scan status summary
    # --------------------------------------------------------
    scan_summary = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed,
            SUM(CASE WHEN status = 'Failed' THEN 1 ELSE 0 END) AS failed,
            SUM(CASE WHEN status = 'Running' THEN 1 ELSE 0 END) AS running
        FROM scans
        """
    ).fetchone()

    # --------------------------------------------------------
    # Distinct exposed services
    # Avoid duplicate rows from repeated scans
    # --------------------------------------------------------
    service_count = conn.execute(
        """
        SELECT COUNT(*)
        FROM (
            SELECT DISTINCT
                asset_id,
                port,
                protocol
            FROM discovered_services
            WHERE state = 'open'
        )
        """
    ).fetchone()[0]

    # --------------------------------------------------------
    # Distinct service list
    # --------------------------------------------------------
    services = conn.execute(
        """
        SELECT DISTINCT
            a.name AS asset_name,
            a.target,
            ds.port,
            ds.protocol,
            ds.service
        FROM discovered_services ds
        JOIN assets a
            ON a.id = ds.asset_id
        WHERE ds.state = 'open'
        ORDER BY a.name, ds.port
        """
    ).fetchall()

    # --------------------------------------------------------
    # Normalized findings summary
    # --------------------------------------------------------
    finding_summary = conn.execute(
        """
        SELECT
            LOWER(COALESCE(severity, 'unknown')) AS severity,
            COUNT(*) AS count
        FROM findings
        GROUP BY LOWER(COALESCE(severity, 'unknown'))
        """
    ).fetchall()

    # --------------------------------------------------------
    # Existing normalized findings
    # --------------------------------------------------------
    findings = conn.execute(
        """
        SELECT
            f.title,
            f.severity,
            f.tool,
            a.name AS asset_name,
            a.target
        FROM findings f
        JOIN assets a
            ON a.id = f.asset_id
        ORDER BY
            CASE LOWER(f.severity)
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                WHEN 'low' THEN 4
                ELSE 5
            END,
            f.created_at DESC
        LIMIT 10
        """
    ).fetchall()

    # --------------------------------------------------------
    # Latest compliance assessment for each asset
    # --------------------------------------------------------
    compliance = conn.execute(
        """
        SELECT
            ca.id,
            a.name AS asset_name,
            a.target,
            ca.framework,
            ca.benchmark_level,
            ca.total_checks,
            ca.passed_checks,
            ca.failed_checks,
            ca.error_checks,
            ca.score,
            ca.created_at
        FROM compliance_assessments ca
        JOIN assets a
            ON a.id = ca.asset_id
        JOIN (
            SELECT
                asset_id,
                MAX(id) AS latest_id
            FROM compliance_assessments
            GROUP BY asset_id
        ) latest
            ON latest.latest_id = ca.id
        ORDER BY a.name
        """
    ).fetchall()

    # --------------------------------------------------------
    # Latest CIS failures / errors
    # --------------------------------------------------------
    compliance_gaps = conn.execute(
        """
        SELECT
            a.name AS asset_name,
            a.target,
            cr.control_id,
            cr.title,
            cr.status,
            cr.severity,
            cr.evidence,
            cr.remediation
        FROM compliance_results cr
        JOIN compliance_assessments ca
            ON ca.id = cr.assessment_id
        JOIN assets a
            ON a.id = ca.asset_id
        JOIN (
            SELECT
                asset_id,
                MAX(id) AS latest_id
            FROM compliance_assessments
            GROUP BY asset_id
        ) latest
            ON latest.latest_id = ca.id
        WHERE cr.status IN ('FAIL', 'ERROR')
        ORDER BY
            CASE LOWER(cr.severity)
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                WHEN 'low' THEN 4
                ELSE 5
            END
        """
    ).fetchall()

    # ---------------------------------------------------------
    # Windows Agent - Current Findings
    # ---------------------------------------------------------

    windows_findings = conn.execute(
        """
        SELECT
            f.id,
            f.asset_id,
            a.name AS asset_name,
            a.target,
            f.scan_id,
            f.template_id,
            f.title,
            f.severity,
            f.matched_at,
            f.description
        FROM findings f
        JOIN assets a
            ON a.id = f.asset_id
        JOIN (
            SELECT
                asset_id,
                MAX(id) AS latest_scan_id
            FROM scans
            WHERE profile = 'windows_agent'
              AND status = 'Completed'
            GROUP BY asset_id
        ) latest
            ON latest.asset_id = f.asset_id
           AND latest.latest_scan_id = f.scan_id
        WHERE f.tool = 'windows_agent'
        ORDER BY
            CASE LOWER(f.severity)
                WHEN 'critical' THEN 1
                WHEN 'high' THEN 2
                WHEN 'medium' THEN 3
                WHEN 'low' THEN 4
                ELSE 5
            END,
            a.name,
            f.title
        """
    ).fetchall()

    # ---------------------------------------------------------
    # Windows Agent - Summary
    # ---------------------------------------------------------

    windows_summary = conn.execute(
        """
        SELECT
            COUNT(DISTINCT s.asset_id) AS assessed_assets,
            COUNT(f.id) AS current_findings
        FROM scans s
        LEFT JOIN findings f
            ON f.scan_id = s.id
           AND f.tool = 'windows_agent'
        WHERE s.profile = 'windows_agent'
          AND s.id IN (
              SELECT MAX(id)
              FROM scans
              WHERE profile = 'windows_agent'
                AND status = 'Completed'
              GROUP BY asset_id
          )
        """
    ).fetchone()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="reports/executive.html",
        context={
            "asset_count": asset_count,
            "scan_summary": scan_summary,
            "service_count": service_count,
            "windows_findings": windows_findings,
            "windows_summary": windows_summary,
            "services": services,
            "finding_summary": finding_summary,
            "findings": findings,
            "compliance": compliance,
            "compliance_gaps": compliance_gaps,
        },
    )



#############################################7.6 End Executive Report##########################




########### CIS Linux POST ############


@app.post("/tools/cis-linux/run")
def run_cis_linux_assessment(
    asset_id: int = Form(...),
    scanner_id: int = Form(...),
    credential_profile_id: int = Form(...),
    benchmark: str = Form(...),
    benchmark_level: str = Form(...),
    assessment_scope: str = Form(...),
):
    conn = get_db()

    try:
        asset = conn.execute(
            """
            SELECT id, name, target, status
            FROM assets
            WHERE id = ?
            """,
            (asset_id,),
        ).fetchone()

        scanner = conn.execute(
            """
            SELECT id, name, ip_address, ssh_port, username, status
            FROM scanners
            WHERE id = ?
            """,
            (scanner_id,),
        ).fetchone()

        credential = conn.execute(
            """
            SELECT id, name, username ,secret_file, status, asset_id, auth_type
            FROM credential_profiles
            WHERE id = ?
            """,
            (credential_profile_id,),
        ).fetchone()

        if not asset:
            raise HTTPException(
                status_code=404,
                detail="Asset not found",
            )

        if asset["status"] != "Authorized":
            raise HTTPException(
                status_code=403,
                detail="Asset is not authorized for scanning",
            )

        if not scanner:
            raise HTTPException(
                status_code=404,
                detail="Scanner not found",
            )

        if scanner["status"] != "Online":
            raise HTTPException(
                status_code=400,
                detail="Scanner is not online",
            )

        if not credential:
            raise HTTPException(
                status_code=404,
                detail="Credential profile not found",
            )

        if credential["status"] != "Enabled":
            raise HTTPException(
                status_code=400,
                detail="Credential profile is not enabled",
            )

        if credential["asset_id"] and credential["asset_id"] != asset_id:
            raise HTTPException(
                status_code=400,
                detail="Credential profile does not belong to this asset",
            )

        # -----------------------------------------------------
        # Create scan record
        # -----------------------------------------------------

        cursor = conn.execute(
            """
            INSERT INTO scans (
                asset_id,
                scanner_id,
                profile,
                status,
                started_at
            )
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            """,
            (
                asset_id,
                scanner_id,
                "cis-aligned-linux",
                "Running",
            ),
        )

        scan_id = cursor.lastrowid

        conn.commit()

        # -----------------------------------------------------
        # Connect OpenShield -> Kali
        # -----------------------------------------------------

        kali_ssh = paramiko.SSHClient()
        kali_ssh.set_missing_host_key_policy(
            paramiko.AutoAddPolicy()
        )

        kali_ssh.connect(
            hostname=scanner["ip_address"],
            port=scanner["ssh_port"] or 22,
            username=scanner["username"],
	    key_filename=SSH_PRIVATE_KEY,
            timeout=15,
        )

        try:
            results = run_cis_aligned_linux_checks(
                kali_ssh=kali_ssh,
                target_ip=asset["target"],
                username=credential["username"],
                private_key_path=credential["secret_file"],
            )
        finally:
            kali_ssh.close()

        # -----------------------------------------------------
        # Create compliance assessment
        # -----------------------------------------------------

        total_checks = len(results)

        passed_checks = sum(
            1 for r in results
            if r["status"] == "PASS"
        )

        failed_checks = sum(
            1 for r in results
            if r["status"] == "FAIL"
        )

        not_applicable_checks = sum(
            1 for r in results
            if r["status"] == "N/A"
        )

        error_checks = sum(
            1 for r in results
            if r["status"] == "ERROR"
        )

        scored_checks = (
            passed_checks +
            failed_checks
        )

        if scored_checks > 0:
            score = round(
                (passed_checks / scored_checks) * 100,
                2,
            )
        else:
            score = 0.0

        cursor = conn.execute(
            """
            INSERT INTO compliance_assessments (
                scan_id,
                asset_id,
                framework,
                benchmark,
                benchmark_level,
                assessment_scope,
                total_checks,
                passed_checks,
                failed_checks,
                not_applicable_checks,
                error_checks,
                score
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                asset_id,
                "CIS-Aligned",
                benchmark,
                benchmark_level,
                assessment_scope,
                total_checks,
                passed_checks,
                failed_checks,
                not_applicable_checks,
                error_checks,
                score,
            ),
        )

        assessment_id = cursor.lastrowid

        # -----------------------------------------------------
        # Store individual controls
        # -----------------------------------------------------

        for result in results:
            conn.execute(
                """
                INSERT INTO compliance_results (
                    assessment_id,
                    control_id,
                    title,
                    status,
                    severity,
                    evidence,
                    remediation
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    assessment_id,
                    result["control_id"],
                    result["title"],
                    result["status"],
                    result["severity"],
                    result["evidence"],
                    result["remediation"],
                ),
            )

        # -----------------------------------------------------
        # Mark scan complete
        # -----------------------------------------------------

        conn.execute(
            """
            UPDATE scans
            SET
                status = 'Completed',
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (scan_id,),
        )

        conn.commit()

        return RedirectResponse(
            url=f"/scans/{scan_id}",
            status_code=303,
        )

    except Exception as exc:
        conn.rollback()

        print(
            f"CIS assessment error: {exc}"
        )

        raise

    finally:
        conn.close()


################## CIS Linux POST############


####################################AI RECOMMENDATIONS##############
def build_asset_context(conn, asset_id):
    asset = conn.execute(
        """
        SELECT
            id,
            name,
            type,
            target,
            status
        FROM assets
        WHERE id = ?
        """,
        (asset_id,)
    ).fetchone()

    if not asset:
        return None

    services = conn.execute(
        """
        SELECT DISTINCT
            port,
            protocol,
            service
        FROM discovered_services
        WHERE asset_id = ?
        ORDER BY port
        """,
        (asset_id,)
    ).fetchall()

    findings = conn.execute(
        """
        SELECT
            title,
            severity,
            tool
        FROM findings
        WHERE asset_id = ?
        ORDER BY id DESC
        LIMIT 20
        """,
        (asset_id,)
    ).fetchall()

    return {
        "asset": {
            "id": asset["id"],
            "name": asset["name"],
            "type": asset["type"],
            "target": asset["target"],
        },

        "services": [
            {
                "port": row["port"],
                "protocol": row["protocol"],
                "service": row["service"],
            }
            for row in services
        ],

        "existing_findings": [
            {
                "title": row["title"],
                "severity": row["severity"],
                "tool": row["tool"],
            }
            for row in findings
        ],
    }

#########GENAI START##########

############################GENAI Start################
######### GENAI START ##########

GUIDED_ASSESSMENT_CATALOG = {
    "network_discovery": {
        "name": "Network Discovery",
        "description": "Identify reachable services and exposed ports.",
        "tool": "nmap",
    },

    "vulnerability_scan": {
        "name": "Vulnerability Assessment",
        "description": "Identify known vulnerabilities and security exposures.",
        "tool": "nuclei",
    },

    "web_assessment": {
        "name": "Web Application Assessment",
        "description": "Assess web technologies, directories and common web security issues.",
        "tool": "web",
    },

    "windows_security": {
        "name": "Windows Security Assessment",
        "description": "Review Windows Defender, firewall, local administrators and exposed services.",
        "tool": "windows_agent",
    },

    "iis_security": {
        "name": "IIS Security Assessment",
        "description": "Review IIS exposure and security configuration.",
        "tool": "windows_agent",
    },

    "cis_windows": {
        "name": "CIS-Aligned Windows Assessment",
        "description": "Evaluate Windows configuration against selected CIS-aligned controls.",
        "tool": "windows_agent",
    },

    "linux_credentialed": {
        "name": "Linux Credentialed Assessment",
        "description": "Review Linux configuration, packages, services and updates.",
        "tool": "credentialed_linux",
    },

    "cis_linux": {
        "name": "CIS-Aligned Linux Assessment",
        "description": "Evaluate Linux configuration against selected CIS-aligned controls.",
        "tool": "cis_linux",
    },
}

######### GENAI STOP ##########
#####GENAI STOP########
def get_genai_assessment_plan(asset_context, goal):
    """
    Use Gemini to recommend OpenShield assessment modules.
    Gemini recommends only. It does not execute security tools.
    """

    client = genai.Client()

    approved_modules = list(GUIDED_ASSESSMENT_CATALOG.keys())

    prompt = f"""
You are the guidance engine for OpenShield, a cybersecurity
assessment platform for resource-constrained organizations.

USER GOAL:
{goal}

ASSET CONTEXT:
{json.dumps(asset_context, indent=2)}

APPROVED ASSESSMENT MODULES:
{json.dumps(approved_modules)}

Your job is to recommend the most appropriate security assessments.

SECURITY RULES:
1. Select ONLY modules from APPROVED ASSESSMENT MODULES.
2. Never generate shell commands.
3. Never generate PowerShell commands.
4. Never generate exploitation instructions.
5. Do not invent assessment modules.
6. Recommend only assessments relevant to the asset and user goal.

Return ONLY JSON in this format:

{{
    "recommended_assessments": [
        "module_name"
    ],
    "reason": "Short explanation of why these assessments are recommended."
}}
"""

    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt,
    )

    try:
        result = json.loads(
            response.text.replace("```json", "").replace("```", "").strip()
        )
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="GenAI returned an invalid assessment plan"
        )

    recommended = result.get("recommended_assessments", [])

    # Critical security boundary
    recommended = validate_guided_assessment_plan(recommended)

    return {
        "recommended_assessments": recommended,
        "reason": result.get("reason", "")
    }






def validate_guided_assessment_plan(plan):
    """
    Only allow assessment modules explicitly supported by OpenShield.
    """
    valid_modules = []

    for module in plan:
        if module in GUIDED_ASSESSMENT_CATALOG:
            valid_modules.append(module)

    return valid_modules

@app.post("/api/genai/guided-assessment")
async def guided_assessment(payload: dict = Body(...)):
    asset_id = payload.get("asset_id")
    goal = payload.get("goal", "").strip()

    if not asset_id:
        raise HTTPException(status_code=400, detail="asset_id is required")

    if not goal:
        raise HTTPException(status_code=400, detail="goal is required")

    conn = get_db()

    try:
        asset_context = build_asset_context(conn, asset_id)

        if not asset_context:
            raise HTTPException(status_code=404, detail="Asset not found")
        # ---------------------------------------------------------
        # GenAI Guided Assessment
        # ---------------------------------------------------------

        genai_used = False
        genai_reason = ""

        try:
            ai_plan = get_genai_assessment_plan(
                asset_context,
                goal
            )

            recommended = ai_plan["recommended_assessments"]
            genai_reason = ai_plan["reason"]
            genai_used = True

        except Exception as e:
            print(f"GenAI recommendation failed: {e}")

            # -----------------------------------------------------
            # Deterministic fallback
            # -----------------------------------------------------

            recommended = ["network_discovery"]

            asset_type = (
                asset_context["asset"].get("type") or ""
            ).lower()

            services = asset_context.get("services", [])

            open_ports = {
                int(service["port"])
                for service in services
                if service.get("port") is not None
            }

            if "windows" in asset_type:
                recommended.append("windows_security")
                recommended.append("cis_windows")

                if 80 in open_ports or 443 in open_ports:
                    recommended.append("iis_security")

            elif "linux" in asset_type:
                recommended.append("linux_credentialed")
                recommended.append("cis_linux")

                if 80 in open_ports or 443 in open_ports:
                    recommended.append("web_assessment")

            if 80 in open_ports or 443 in open_ports:
                recommended.append("vulnerability_scan")

            recommended = list(dict.fromkeys(recommended))
            recommended = validate_guided_assessment_plan(
                recommended
            )

            genai_reason = (
                "GenAI was unavailable. OpenShield generated this "
                "assessment plan using its deterministic guidance engine."
            )

        # Temporary deterministic recommendation logic.
        # We will replace this with a real GenAI call next.
        # anshu recommended = ["network_discovery"]

      #  asset_type = (
      #     asset_context["asset"].get("type") or ""
       # ).lower()

       # services = asset_context.get("services", [])

        #open_ports = {
        #    int(service["port"])
        #    for service in services
        #    if service.get("port") is not None
        #}

        #if "windows" in asset_type:
        #    recommended.append("windows_security")
        #    recommended.append("cis_windows")

        #    if 80 in open_ports or 443 in open_ports:
        #        recommended.append("iis_security")

        #elif "linux" in asset_type:
        #    recommended.append("linux_credentialed")
        #    recommended.append("cis_linux")

        #    if 80 in open_ports or 443 in open_ports:
        #        recommended.append("web_assessment")

        #if 80 in open_ports or 443 in open_ports:
        #    recommended.append("vulnerability_scan")

        # Remove duplicates while preserving order
        #recommended = list(dict.fromkeys(recommended))

        # Validate against approved OpenShield capabilities
        recommended = validate_guided_assessment_plan(recommended)

        recommendations = []

        for module in recommended:
            details = GUIDED_ASSESSMENT_CATALOG[module]

            recommendations.append({
                "module": module,
                "name": details["name"],
                "description": details["description"],
                "tool": details["tool"],
            })
        return {
            "asset": asset_context["asset"],
            "goal": goal,
            "recommended_assessments": recommendations,
            "guidance": {
                "provider": "gemini" if genai_used else "openshield",
                "genai_used": genai_used,
                "reason": genai_reason,
            },
            "status": "recommendation_ready",
        }
        #return {
        #    "asset": asset_context["asset"],
        #    "goal": goal,
        #    "recommended_assessments": recommendations,
        #    "status": "recommendation_ready",
        #}

    finally:
        conn.close()
###########################AI RECOMMENDATIONS ENDS############

##############################Winwodws Agent########################
def normalize_windows_agent_findings(conn, scan_id, asset_id, report):
    defender = report.get("defender", {})

    # ---------------------------------------------------------
    # Microsoft Defender Antivirus
    # ---------------------------------------------------------

    if defender.get("antivirus_enabled") is False:
        conn.execute(
            """
            INSERT INTO findings (
                scan_id,
                asset_id,
                tool,
                template_id,
                title,
                severity,
                matched_at,
                description,
                reference
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                asset_id,
                "windows_agent",
                "WIN-DEFENDER-001",
                "Microsoft Defender Antivirus Disabled",
                "high",
                "Microsoft Defender",
                "Microsoft Defender Antivirus is disabled on the Windows endpoint.",
                "OpenShield Windows Security Assessment",
            ),
        )

    # ---------------------------------------------------------
    # Microsoft Defender Real-Time Protection
    # ---------------------------------------------------------

    if defender.get("realtime_enabled") is False:
        conn.execute(
            """
            INSERT INTO findings (
                scan_id,
                asset_id,
                tool,
                template_id,
                title,
                severity,
                matched_at,
                description,
                reference
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                asset_id,
                "windows_agent",
                "WIN-DEFENDER-002",
                "Microsoft Defender Real-Time Protection Disabled",
                "high",
                "Microsoft Defender",
                "Microsoft Defender real-time protection is disabled on the Windows endpoint.",
                "OpenShield Windows Security Assessment",
            ),
        )

    # ---------------------------------------------------------
    # Microsoft Defender Behavior Monitoring
    # ---------------------------------------------------------

    if defender.get("behavior_monitor") is False:
        conn.execute(
            """
            INSERT INTO findings (
                scan_id,
                asset_id,
                tool,
                template_id,
                title,
                severity,
                matched_at,
                description,
                reference
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                asset_id,
                "windows_agent",
                "WIN-DEFENDER-003",
                "Microsoft Defender Behavior Monitoring Disabled",
                "medium",
                "Microsoft Defender",
                "Microsoft Defender behavior monitoring is disabled on the Windows endpoint.",
                "OpenShield Windows Security Assessment",
            ),
        )

##############################################
    # ---------------------------------------------------------
    # Windows Firewall Profiles
    # ---------------------------------------------------------

    firewall_profiles = report.get("firewall", [])

    for profile in firewall_profiles:
        profile_name = profile.get("Name", "Unknown")

        if profile.get("Enabled") in (False, 0):
            conn.execute(
                """
                INSERT INTO findings (
                    scan_id,
                    asset_id,
                    tool,
                    template_id,
                    title,
                    severity,
                    matched_at,
                    description,
                    reference
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    scan_id,
                    asset_id,
                    "windows_agent",
                    f"WIN-FIREWALL-{profile_name.upper()}",
                    f"Windows Firewall {profile_name} Profile Disabled",
                    "high",
                    f"Windows Firewall - {profile_name}",
                    f"The Windows Firewall {profile_name} profile is disabled on the endpoint.",
                    "OpenShield Windows Security Assessment",
                ),
            )

    # ---------------------------------------------------------
    # IIS HTTP Without HTTPS
    # ---------------------------------------------------------

    iis = report.get("iis", {})
    listening_ports = report.get("listening_ports", [])

    if iis.get("installed") is True:
        open_ports = set()

        for port_entry in listening_ports:
            port = port_entry.get("LocalPort")

            if port is not None:
                try:
                    open_ports.add(int(port))
                except (TypeError, ValueError):
                    pass

        if 80 in open_ports and 443 not in open_ports:
            conn.execute(
                """
                INSERT INTO findings (
                    scan_id,
                    asset_id,
                    tool,
                    template_id,
                    title,
                    severity,
                    matched_at,
                    description,
                    reference
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    scan_id,
                    asset_id,
                    "windows_agent",
                    "WIN-IIS-001",
                    "IIS Web Server Using HTTP Without HTTPS",
                    "medium",
                    "TCP/80",
                    "IIS is installed and HTTP is listening on TCP port 80, "
                    "but HTTPS was not detected on TCP port 443. "
                    "Unencrypted HTTP traffic may expose sensitive information in transit.",
                    "OpenShield Windows Security Assessment",
                ),
            )
    # ---------------------------------------------------------
    # Remote Desktop (RDP) Exposure
    # ---------------------------------------------------------

    if 3389 in open_ports:
        conn.execute(
            """
            INSERT INTO findings (
                scan_id,
                asset_id,
                tool,
                template_id,
                title,
                severity,
                matched_at,
                description,
                reference
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                asset_id,
                "windows_agent",
                "WIN-RDP-001",
                "Remote Desktop Service Exposed",
                "medium",
                "TCP/3389",
                "Remote Desktop Protocol (RDP) is listening on TCP port 3389. "
                "Review whether RDP access is required and appropriately restricted "
                "by firewall rules, network segmentation, and authentication controls.",
                "OpenShield Windows Security Assessment",
            ),
        )

    # ---------------------------------------------------------
    # SMB Exposure
    # ---------------------------------------------------------

    if 445 in open_ports:
        conn.execute(
            """
            INSERT INTO findings (
                scan_id,
                asset_id,
                tool,
                template_id,
                title,
                severity,
                matched_at,
                description,
                reference
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                asset_id,
                "windows_agent",
                "WIN-SMB-001",
                "SMB Service Exposed",
                "medium",
                "TCP/445",
                "Server Message Block (SMB) is listening on TCP port 445. "
                "Review whether SMB access is required and restrict access to "
                "trusted networks and authorized systems.",
                "OpenShield Windows Security Assessment",
            ),
        )
@app.post("/api/agents/windows/report")
def receive_windows_agent_report(
    report: dict = Body(...),
    authorization: str | None = Header(None),
):
    # ---------------------------------------------------------
    # Authenticate Windows Agent
    # ---------------------------------------------------------

    expected_token = os.getenv("OPENSHIELD_WINDOWS_AGENT_TOKEN")

    if not expected_token:
        raise HTTPException(
            status_code=500,
            detail="Windows agent authentication is not configured",
        )

    expected_header = f"Bearer {expected_token}"

    if authorization != expected_header:
        raise HTTPException(
            status_code=401,
            detail="Unauthorized agent",
        )

    # ---------------------------------------------------------
    # Open Database
    # ---------------------------------------------------------

    conn = get_db()

    try:
        # -----------------------------------------------------
        # Read Agent Report
        # -----------------------------------------------------

        hostname = report.get("hostname")
        agent_version = report.get("agent_version")
        collected_at = report.get("collected_at")

        os_info = report.get("os", {})

        # -----------------------------------------------------
        # Determine Windows IP Address
        # -----------------------------------------------------

        ip_address = None
        network = report.get("network", [])

        if network:
            ip_address = network[0].get("IPAddress")

        if not ip_address:
            raise HTTPException(
                status_code=400,
                detail="Windows agent report does not contain an IP address",
            )

        # -----------------------------------------------------
        # Find OpenShield Asset
        # -----------------------------------------------------

        asset = conn.execute(
            """
            SELECT id
            FROM assets
            WHERE target = ?
              AND status = 'Authorized'
            """,
            (ip_address,),
        ).fetchone()

        if not asset:
            raise HTTPException(
                status_code=404,
                detail=f"No authorized OpenShield asset found for {ip_address}",
            )

        asset_id = asset["id"]

        # -----------------------------------------------------
        # Create Windows Agent Assessment
        # -----------------------------------------------------

        scan_cursor = conn.execute(
            """
            INSERT INTO scans (
                asset_id,
                scanner_id,
                profile,
                status,
                started_at,
                completed_at
            )
            VALUES (
                ?,
                ?,
                ?,
                'Completed',
                CURRENT_TIMESTAMP,
                CURRENT_TIMESTAMP
            )
            """,
            (
                asset_id,
                1,
                "windows_agent",
            ),
        )

        scan_id = scan_cursor.lastrowid

        # -----------------------------------------------------
        # Store Raw Windows Agent Report
        # -----------------------------------------------------

        cursor = conn.execute(
            """
            INSERT INTO windows_agent_reports (
                hostname,
                ip_address,
                agent_version,
                os_caption,
                os_version,
                os_build,
                raw_json,
                collected_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                hostname,
                ip_address,
                agent_version,
                os_info.get("caption"),
                os_info.get("version"),
                os_info.get("build_number"),
                json.dumps(report),
                collected_at,
            ),
        )

        report_id = cursor.lastrowid
        normalize_windows_agent_findings(
            conn=conn,
            scan_id=scan_id,
            asset_id=asset_id,
            report=report,
        )

        # -----------------------------------------------------
        # Commit
        # -----------------------------------------------------

        conn.commit()

        # -----------------------------------------------------
        # Return Result to Windows Agent
        # -----------------------------------------------------

        return {
            "status": "accepted",
            "report_id": report_id,
            "scan_id": scan_id,
            "asset_id": asset_id,
            "hostname": hostname,
        }

    finally:
        conn.close()

##############################Windows Agent Ends###################
@app.post("/tools/nuclei/run", response_class=HTMLResponse)
def run_nuclei_tool(
    request: Request,
    asset_id: int = Form(...),
    scanner_id: int = Form(...),
    scan_type: str = Form(...),
    severity: list[str] = Form(...),
    auth_profile_id: int | None = Form(None),
):
    """Run an approved Nuclei assessment using the selected Kali scanner."""

    conn = get_db()
    client = None

    # --------------------------------------------------------
    # Validate authorized asset
    # --------------------------------------------------------
    asset = conn.execute(
        """
        SELECT id, name, target, status
        FROM assets
        WHERE id = ?
        """,
        (asset_id,),
    ).fetchone()

    if not asset or asset["status"] != "Authorized":
        conn.close()
        return HTMLResponse(
            "Selected asset is not authorized.",
            status_code=400,
        )

    # --------------------------------------------------------
    # Validate Kali scanner
    # --------------------------------------------------------
    scanner = conn.execute(
        """
        SELECT
            id,
            name,
            ip_address,
            ssh_port,
            username,
            status
        FROM scanners
        WHERE id = ?
        """,
        (scanner_id,),
    ).fetchone()

    if not scanner or scanner["status"] != "Online":
        conn.close()
        return HTMLResponse(
            "Selected Kali scanner is not available.",
            status_code=400,
        )

    # --------------------------------------------------------
    # Validate scan type
    # --------------------------------------------------------
    allowed_scan_types = {
        "standard",
        "authenticated",
    }

    if scan_type not in allowed_scan_types:
        conn.close()
        return HTMLResponse(
            "Invalid Nuclei scan type.",
            status_code=400,
        )

    # --------------------------------------------------------
    # Validate severity
    # --------------------------------------------------------
    allowed_severities = {
        "low",
        "medium",
        "high",
        "critical",
    }

    selected_severities = [
        item
        for item in severity
        if item in allowed_severities
    ]

    if not selected_severities:
        conn.close()
        return HTMLResponse(
            "At least one valid severity must be selected.",
            status_code=400,
        )

    severity_value = ",".join(selected_severities)

    # --------------------------------------------------------
    # Build standard Nuclei command
    # --------------------------------------------------------
    command_parts = [
        "nuclei",
        "-u",
        asset["target"],
        "-jsonl",
        "-severity",
        severity_value,
    ]

    profile_name = "nuclei"

    # --------------------------------------------------------
    # Authenticated Nuclei scan
    # --------------------------------------------------------
    if scan_type == "authenticated":

        if not auth_profile_id:
            conn.close()
            return HTMLResponse(
                "Authentication profile is required for "
                "an authenticated Nuclei scan.",
                status_code=400,
            )

        auth_profile = conn.execute(
            """
            SELECT
                id,
                asset_id,
                name,
                auth_type,
                secret_file,
                status
            FROM authentication_profiles
            WHERE id = ?
              AND status = 'Enabled'
            """,
            (auth_profile_id,),
        ).fetchone()

        if not auth_profile:
            conn.close()
            return HTMLResponse(
                "Selected authentication profile is invalid.",
                status_code=400,
            )

        # Prevent credentials belonging to another asset
        # from being used against this target.
        if auth_profile["asset_id"] != asset_id:
            conn.close()
            return HTMLResponse(
                "Authentication profile does not belong "
                "to the selected asset.",
                status_code=400,
            )

        secret_file = auth_profile["secret_file"]

        command_parts.extend([
            "-sf",
            secret_file,
        ])

        profile_name = "authenticated_vulnerability"

    # --------------------------------------------------------
    # Safely construct command
    # --------------------------------------------------------
    command = " ".join(
        shlex.quote(str(part))
        for part in command_parts
    )

    # --------------------------------------------------------
    # Create scan database record
    # --------------------------------------------------------
    cursor = conn.execute(
        """
        INSERT INTO scans (
            asset_id,
            scanner_id,
            profile,
            status,
            started_at
        )
        VALUES (?, ?, ?, 'Running', CURRENT_TIMESTAMP)
        """,
        (
            asset_id,
            scanner_id,
            profile_name,
        ),
    )

    scan_id = cursor.lastrowid
    conn.commit()

    try:

        # ----------------------------------------------------
        # Connect to Kali
        # ----------------------------------------------------
        client = paramiko.SSHClient()

        # Development configuration.
        # Use strict host-key validation in production.
        client.set_missing_host_key_policy(
            paramiko.AutoAddPolicy()
        )

        client.connect(
            hostname=scanner["ip_address"],
            port=scanner["ssh_port"],
            username=scanner["username"],
            key_filename=SSH_PRIVATE_KEY,
            timeout=10,
        )

        # ----------------------------------------------------
        # Execute Nuclei
        # ----------------------------------------------------
        _, stdout, stderr = client.exec_command(command)

        scan_output = stdout.read().decode(
            errors="replace"
        )

        error_output = stderr.read().decode(
            errors="replace"
        )

        exit_code = stdout.channel.recv_exit_status()

        if error_output:
            scan_output += "\n" + error_output

        # ----------------------------------------------------
        # Parse Nuclei findings
        # ----------------------------------------------------
        if exit_code == 0:

            store_nuclei_findings(
                conn=conn,
                scan_id=scan_id,
                asset_id=asset_id,
                jsonl_output=scan_output,
            )

        # ----------------------------------------------------
        # Store raw scanner output
        # ----------------------------------------------------
        conn.execute(
            """
            INSERT INTO scan_results (
                scan_id,
                tool,
                command,
                raw_output,
                exit_code
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                "nuclei",
                command,
                scan_output,
                exit_code,
            ),
        )

        # ----------------------------------------------------
        # Set final status
        # ----------------------------------------------------
        final_status = (
            "Completed"
            if exit_code == 0
            else "Failed"
        )

        conn.execute(
            """
            UPDATE scans
            SET status = ?,
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                final_status,
                scan_id,
            ),
        )

        conn.commit()

    except Exception as exc:

        conn.execute(
            """
            UPDATE scans
            SET status = 'Failed',
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (scan_id,),
        )

        conn.commit()
        conn.close()

        return HTMLResponse(
            f"Nuclei scan failed: {exc}",
            status_code=500,
        )

    finally:

        if client:
            client.close()

    conn.close()

    # --------------------------------------------------------
    # Redirect to existing scan-details page
    # --------------------------------------------------------
    return RedirectResponse(
        url=f"/scans/{scan_id}",
        status_code=303,
    )


@app.post("/tools/nmap/run", response_class=HTMLResponse)
def run_nmap_tool(
    request: Request,
    asset_id: int = Form(...),
    scanner_id: int = Form(...),
    port_profile: str = Form(...),
    service_detection: str | None = Form(None),
    os_detection: str | None = Form(None),
):
    """Run an approved Nmap assessment through the selected Kali scanner."""

    conn = get_db()
    client = None

    # --------------------------------------------------------
    # Validate asset
    # --------------------------------------------------------
    asset = conn.execute(
        """
        SELECT id, name, target, status
        FROM assets
        WHERE id = ?
        """,
        (asset_id,),
    ).fetchone()

    if not asset or asset["status"] != "Authorized":
        conn.close()
        return HTMLResponse(
            "Selected asset is not authorized.",
            status_code=400,
        )

    # --------------------------------------------------------
    # Validate Kali scanner
    # --------------------------------------------------------
    scanner = conn.execute(
        """
        SELECT
            id,
            name,
            ip_address,
            ssh_port,
            username,
            status
        FROM scanners
        WHERE id = ?
        """,
        (scanner_id,),
    ).fetchone()

    if not scanner or scanner["status"] != "Online":
        conn.close()
        return HTMLResponse(
            "Selected Kali scanner is not available.",
            status_code=400,
        )

    # --------------------------------------------------------
    # Approved port profiles
    # --------------------------------------------------------
    port_profiles = {
        "top100": [
            "--top-ports",
            "100",
        ],
        "top1000": [
            "--top-ports",
            "1000",
        ],
        "all": [
            "-p-",
        ],
    }

    if port_profile not in port_profiles:
        conn.close()
        return HTMLResponse(
            "Invalid Nmap port profile.",
            status_code=400,
        )

    # --------------------------------------------------------
    # Construct approved Nmap command
    # --------------------------------------------------------
    command_parts = [
        "nmap",
        "-sT",
    ]

    command_parts.extend(port_profiles[port_profile])

    if service_detection == "yes":
        command_parts.append("-sV")

    if os_detection == "yes":
        command_parts.append("-O")

    # XML output is required by our existing parser.
    command_parts.extend([
        "-oX",
        "-",
        asset["target"],
    ])

    command = " ".join(
        shlex.quote(str(part))
        for part in command_parts
    )

    # --------------------------------------------------------
    # Create scan record
    # --------------------------------------------------------
    cursor = conn.execute(
        """
        INSERT INTO scans (
            asset_id,
            scanner_id,
            profile,
            status,
            started_at
        )
        VALUES (?, ?, ?, 'Running', CURRENT_TIMESTAMP)
        """,
        (
            asset_id,
            scanner_id,
            "nmap",
        ),
    )

    scan_id = cursor.lastrowid
    conn.commit()

    try:

        # ----------------------------------------------------
        # Connect to Kali
        # ----------------------------------------------------
        client = paramiko.SSHClient()

        # Development configuration.
        # Replace with strict host-key validation for production.
        client.set_missing_host_key_policy(
            paramiko.AutoAddPolicy()
        )

        client.connect(
            hostname=scanner["ip_address"],
            port=scanner["ssh_port"],
            username=scanner["username"],
            key_filename=SSH_PRIVATE_KEY,
            timeout=10,
        )

        # ----------------------------------------------------
        # Execute Nmap
        # ----------------------------------------------------
        _, stdout, stderr = client.exec_command(command)

        scan_output = stdout.read().decode(
            errors="replace"
        )

        error_output = stderr.read().decode(
            errors="replace"
        )

        exit_code = stdout.channel.recv_exit_status()

        if error_output:
            scan_output += "\n" + error_output

        # ----------------------------------------------------
        # Parse discovered services
        # ----------------------------------------------------
        if exit_code == 0:

            try:
                store_nmap_services(
                    conn=conn,
                    scan_id=scan_id,
                    asset_id=asset_id,
                    xml_output=scan_output,
                )

            except ET.ParseError as exc:
                print(
                    f"Nmap XML parsing failed: {exc}"
                )

        # ----------------------------------------------------
        # Store raw result
        # ----------------------------------------------------
        conn.execute(
            """
            INSERT INTO scan_results (
                scan_id,
                tool,
                command,
                raw_output,
                exit_code
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                "nmap",
                command,
                scan_output,
                exit_code,
            ),
        )

        # ----------------------------------------------------
        # Final scan status
        # ----------------------------------------------------
        final_status = (
            "Completed"
            if exit_code == 0
            else "Failed"
        )

        conn.execute(
            """
            UPDATE scans
            SET status = ?,
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                final_status,
                scan_id,
            ),
        )

        conn.commit()

    except Exception as exc:

        conn.execute(
            """
            UPDATE scans
            SET status = 'Failed',
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (scan_id,),
        )

        conn.commit()
        conn.close()

        return HTMLResponse(
            f"Nmap scan failed: {exc}",
            status_code=500,
        )

    finally:

        if client:
            client.close()

    conn.close()

    # --------------------------------------------------------
    # Send user to existing scan-details page
    # --------------------------------------------------------
    return RedirectResponse(
        url=f"/scans/{scan_id}",
        status_code=303,
    )



########## DIRB POST#####
@app.post("/tools/dirb/run", response_class=HTMLResponse)
def run_dirb_tool(
    request: Request,
    asset_id: int = Form(...),
    scanner_id: int = Form(...),
    protocol: str = Form(...),
    wordlist: str = Form(...),
):
    """Run an approved DIRB web content discovery scan through the selected Kali scanner."""

    conn = get_db()
    client = None

    # --------------------------------------------------------
    # Validate authorized asset
    # --------------------------------------------------------
    asset = conn.execute(
        """
        SELECT id, name, target, status
        FROM assets
        WHERE id = ?
        """,
        (asset_id,),
    ).fetchone()

    if not asset or asset["status"] != "Authorized":
        conn.close()
        return HTMLResponse(
            "Selected asset is not authorized.",
            status_code=400,
        )

    # --------------------------------------------------------
    # Validate Kali scanner
    # --------------------------------------------------------
    scanner = conn.execute(
        """
        SELECT
            id,
            name,
            ip_address,
            ssh_port,
            username,
            status
        FROM scanners
        WHERE id = ?
        """,
        (scanner_id,),
    ).fetchone()

    if not scanner or scanner["status"] != "Online":
        conn.close()
        return HTMLResponse(
            "Selected Kali scanner is not available.",
            status_code=400,
        )

    # --------------------------------------------------------
    # Validate protocol
    # --------------------------------------------------------
    allowed_protocols = {
        "http",
        "https",
    }

    if protocol not in allowed_protocols:
        conn.close()
        return HTMLResponse(
            "Invalid DIRB protocol.",
            status_code=400,
        )

    # --------------------------------------------------------
    # Approved DIRB wordlists
    # --------------------------------------------------------
    wordlists = {
        "common": "/usr/share/dirb/wordlists/common.txt",
    }

    if wordlist not in wordlists:
        conn.close()
        return HTMLResponse(
            "Invalid DIRB wordlist.",
            status_code=400,
        )

    # --------------------------------------------------------
    # Construct approved DIRB target
    # --------------------------------------------------------
    target_url = f"{protocol}://{asset['target']}/"

    command_parts = [
        "dirb",
        target_url,
        wordlists[wordlist],
    ]

    command = " ".join(
        shlex.quote(str(part))
        for part in command_parts
    )

    # --------------------------------------------------------
    # Create scan record
    # --------------------------------------------------------
    cursor = conn.execute(
        """
        INSERT INTO scans (
            asset_id,
            scanner_id,
            profile,
            status,
            started_at
        )
        VALUES (?, ?, ?, 'Running', CURRENT_TIMESTAMP)
        """,
        (
            asset_id,
            scanner_id,
            "dirb",
        ),
    )

    scan_id = cursor.lastrowid
    conn.commit()

    try:

        # ----------------------------------------------------
        # Connect to Kali
        # ----------------------------------------------------
        client = paramiko.SSHClient()

        # Development configuration.
        # Replace with strict host-key validation for production.
        client.set_missing_host_key_policy(
            paramiko.AutoAddPolicy()
        )

        client.connect(
            hostname=scanner["ip_address"],
            port=scanner["ssh_port"],
            username=scanner["username"],
            key_filename=SSH_PRIVATE_KEY,
            timeout=10,
        )

        # ----------------------------------------------------
        # Execute DIRB
        # ----------------------------------------------------
        _, stdout, stderr = client.exec_command(command)

        scan_output = stdout.read().decode(
            errors="replace"
        )

        error_output = stderr.read().decode(
            errors="replace"
        )

        exit_code = stdout.channel.recv_exit_status()

        if error_output:
            scan_output += "\n" + error_output

        # ----------------------------------------------------
        # Store raw result
        # ----------------------------------------------------
        conn.execute(
            """
            INSERT INTO scan_results (
                scan_id,
                tool,
                command,
                raw_output,
                exit_code
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                "dirb",
                command,
                scan_output,
                exit_code,
            ),
        )

        # ----------------------------------------------------
        # Final scan status
        # ----------------------------------------------------
        final_status = (
            "Completed"
            if exit_code == 0
            else "Failed"
        )

        conn.execute(
            """
            UPDATE scans
            SET status = ?,
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                final_status,
                scan_id,
            ),
        )

        conn.commit()

    except Exception as exc:

        conn.execute(
            """
            UPDATE scans
            SET status = 'Failed',
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (scan_id,),
        )

        conn.commit()

        return HTMLResponse(
            f"DIRB scan failed: {exc}",
            status_code=500,
        )

    finally:

        if client:
            client.close()

        conn.close()

    return RedirectResponse(
        url=f"/scans/{scan_id}",
        status_code=303,
    )
########### DIRB POST END######

# ============================================================
# 8. SECURITY SCAN MANAGEMENT
# ============================================================

@app.get("/scans", response_class=HTMLResponse)
def scans_page(request: Request):
    return render_scans_page(request)


@app.post("/scans", response_class=HTMLResponse)
def run_scan(
    request: Request,
    asset_id: int = Form(...),
    scanner_id: int = Form(...),
    profile: str = Form(...),
    auth_profile_id: int | None = Form(None),
    credential_profile_id: int | None = Form(None),
):
    client = None
    scan_output = None
    conn = get_db()

    asset = conn.execute(
        """
        SELECT id, name, target, status
        FROM assets
        WHERE id = ?
        """,
        (asset_id,),
    ).fetchone()

    scanner = conn.execute(
        """
        SELECT
            id,
            name,
            ip_address,
            ssh_port,
            username,
            status
        FROM scanners
        WHERE id = ?
        """,
        (scanner_id,),
    ).fetchone()

    if not asset or asset["status"] != "Authorized":
        conn.close()
        return render_scans_page(
            request,
            message="Selected asset is not authorized.",
            status="error",
        )

    if not scanner or scanner["status"] != "Online":
        conn.close()
        return render_scans_page(
            request,
            message="Selected Kali scanner is not available.",
            status="error",
        )

    # --------------------------------------------------------
    # 8.1 APPROVED SCAN PROFILES
    # --------------------------------------------------------

    allowed_profiles = {
        "discovery": [
            "nmap",
            "-sT",
            "-sV",
            "--top-ports",
            "100",
            "-oX",
            "-",
            asset["target"],
        ],
        "vulnerability": [
            "nuclei",
            "-u",
            asset["target"],
            "-jsonl",
            "-severity",
            "low,medium,high,critical",
        ],
        "authenticated_vulnerability": None,
        "credentialed_linux": None,
    }

    if profile not in allowed_profiles:
        conn.close()
        return render_scans_page(
            request,
            message="Invalid scan profile.",
            status="error",
        )

    # --------------------------------------------------------
    # 8.2 AUTHENTICATED NUCLEI PROFILE
    # --------------------------------------------------------

    if profile == "authenticated_vulnerability":
        if not auth_profile_id:
            conn.close()
            return render_scans_page(
                request,
                message="Authentication profile is required.",
                status="error",
            )

        auth_profile = conn.execute(
            """
            SELECT
                id,
                asset_id,
                name,
                auth_type,
                secret_file,
                status
            FROM authentication_profiles
            WHERE id = ?
              AND status = 'Enabled'
            """,
            (auth_profile_id,),
        ).fetchone()

        if not auth_profile:
            conn.close()
            return render_scans_page(
                request,
                message="Authentication profile is not valid.",
                status="error",
            )

        if auth_profile["asset_id"] != asset_id:
            conn.close()
            return render_scans_page(
                request,
                message=(
                    "Authentication profile does not belong "
                    "to the selected asset."
                ),
                status="error",
            )

        secret_file = auth_profile["secret_file"]

        if not secret_file.startswith("/etc/openshield/secrets/"):
            conn.close()
            return render_scans_page(
                request,
                message="Invalid secret-file location.",
                status="error",
            )

        command_parts = [
            "nuclei",
            "-u",
            asset["target"],
            "-sf",
            secret_file,
            "-jsonl",
            "-severity",
            "low,medium,high,critical",
        ]

    # --------------------------------------------------------
    # 8.3 CREDENTIALED LINUX PROFILE
    # --------------------------------------------------------

    elif profile == "credentialed_linux":
        if not credential_profile_id:
            conn.close()
            return render_scans_page(
                request,
                message="Credential profile is required.",
                status="error",
            )

        credential_profile = conn.execute(
            """
            SELECT
                id,
                asset_id,
                name,
                username,
                auth_type,
                secret_file,
                status
            FROM credential_profiles
            WHERE id = ?
              AND status = 'Enabled'
            """,
            (credential_profile_id,),
        ).fetchone()

        if not credential_profile:
            conn.close()
            return render_scans_page(
                request,
                message="Credential profile is not valid.",
                status="error",
            )

        if credential_profile["asset_id"] != asset_id:
            conn.close()
            return render_scans_page(
                request,
                message=(
                    "Credential profile does not belong "
                    "to the selected asset."
                ),
                status="error",
            )

        if credential_profile["auth_type"] != "ssh_key":
            conn.close()
            return render_scans_page(
                request,
                message="Only SSH-key credential profiles are supported.",
                status="error",
            )

        credential_file = credential_profile["secret_file"]
        target_username = credential_profile["username"]

        if not credential_file.startswith(
            "/etc/openshield/credentials/"
        ):
            conn.close()
            return render_scans_page(
                request,
                message="Invalid credential-file location.",
                status="error",
            )

        # Commands executed by Kali on the authorized Linux target.
        audit_command = (
            "echo '=== HOSTNAME ==='; hostname; "
            "echo '=== OS ==='; cat /etc/os-release 2>/dev/null; "
            "echo '=== KERNEL ==='; uname -a; "
            "echo '=== LISTENING PORTS ==='; "
            "ss -lntup 2>/dev/null; "
            "echo '=== RUNNING SERVICES ==='; "
            "systemctl --type=service --state=running "
            "--no-pager 2>/dev/null; "
            "echo '=== INSTALLED PACKAGES ==='; "
            "if command -v dpkg-query >/dev/null 2>&1; then "
            "dpkg-query -W; "
            "elif command -v rpm >/dev/null 2>&1; then "
            "rpm -qa; "
            "fi; "
            "echo '=== SECURITY UPDATES ==='; "
            "apt-get -s upgrade 2>/dev/null | "
            "grep '^Inst' | grep -i security || true"
        )

        command_parts = [
            "ssh",
            "-i",
            credential_file,
            "-o",
            "IdentitiesOnly=yes",
            "-o",
            "BatchMode=yes",
            "-o",
            "ConnectTimeout=10",
            f"{target_username}@{asset['target']}",
            audit_command,
        ]

    # --------------------------------------------------------
    # 8.4 STANDARD NMAP OR NUCLEI PROFILE
    # --------------------------------------------------------

    else:
        command_parts = allowed_profiles[profile]

    # --------------------------------------------------------
    # 8.5 BUILD COMMAND
    # --------------------------------------------------------

    command = " ".join(
        shlex.quote(str(part))
        for part in command_parts
    )

    # --------------------------------------------------------
    # 8.6 CREATE SCAN RECORD
    # --------------------------------------------------------

    cursor = conn.execute(
        """
        INSERT INTO scans (
            asset_id,
            scanner_id,
            profile,
            status,
            started_at
        )
        VALUES (?, ?, ?, 'Running', CURRENT_TIMESTAMP)
        """,
        (
            asset_id,
            scanner_id,
            profile,
        ),
    )

    scan_id = cursor.lastrowid
    conn.commit()

    # --------------------------------------------------------
    # 8.7 EXECUTE SCAN ON KALI
    # --------------------------------------------------------

    try:
        client = paramiko.SSHClient()

        # TODO: Replace AutoAddPolicy with strict host-key verification.
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        client.connect(
            hostname=scanner["ip_address"],
            port=scanner["ssh_port"],
            username=scanner["username"],
            key_filename=SSH_PRIVATE_KEY,
            timeout=10,
        )

        _, stdout, stderr = client.exec_command(command)

        scan_output = stdout.read().decode()
        error_output = stderr.read().decode()
        exit_code = stdout.channel.recv_exit_status()

        # ----------------------------------------------------
        # 8.8 PARSE NMAP RESULTS
        # ----------------------------------------------------

        if exit_code == 0 and profile == "discovery":
            try:
                store_nmap_services(
                    conn=conn,
                    scan_id=scan_id,
                    asset_id=asset_id,
                    xml_output=scan_output,
                )
                conn.commit()

            except ET.ParseError as exc:
                print(f"Nmap XML parsing failed: {exc}")

        # ----------------------------------------------------
        # 8.9 PARSE NUCLEI RESULTS
        # ----------------------------------------------------

        if exit_code == 0 and profile in {
            "vulnerability",
            "authenticated_vulnerability",
        }:
            store_nuclei_findings(
                conn=conn,
                scan_id=scan_id,
                asset_id=asset_id,
                jsonl_output=scan_output,
            )
            conn.commit()

        # ----------------------------------------------------
        # 8.10 PARSE CREDENTIALED LINUX RESULTS
        # ----------------------------------------------------

        if exit_code == 0 and profile == "credentialed_linux":
            store_linux_security_update_finding(
                conn=conn,
                scan_id=scan_id,
                asset_id=asset_id,
                scan_output=scan_output,
            )
            conn.commit()

        # Preserve stderr in the raw scan output for troubleshooting.
        if error_output:
            if scan_output:
                scan_output += "\n"
            scan_output += error_output

        # ----------------------------------------------------
        # 8.11 DETERMINE TOOL NAME
        # ----------------------------------------------------

        if profile == "discovery":
            tool_name = "nmap"

        elif profile in {
            "vulnerability",
            "authenticated_vulnerability",
        }:
            tool_name = "nuclei"

        elif profile == "credentialed_linux":
            tool_name = "ssh-credentialed-audit"

        else:
            tool_name = "unknown"

        # ----------------------------------------------------
        # 8.12 STORE RAW SCAN OUTPUT
        # ----------------------------------------------------

        conn.execute(
            """
            INSERT INTO scan_results (
                scan_id,
                tool,
                command,
                raw_output,
                exit_code
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                scan_id,
                tool_name,
                command,
                scan_output,
                exit_code,
            ),
        )

        # ----------------------------------------------------
        # 8.13 FINALIZE SCAN STATUS
        # ----------------------------------------------------

        if exit_code == 0:
            final_status = "Completed"
            message = (
                f"Scan completed successfully against "
                f"{asset['target']}."
            )
            status = "success"
        else:
            final_status = "Failed"
            message = (
                f"Scan failed against {asset['target']} "
                f"with exit code {exit_code}."
            )
            status = "error"

        conn.execute(
            """
            UPDATE scans
            SET
                status = ?,
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                final_status,
                scan_id,
            ),
        )

        conn.commit()

    except Exception as exc:
        conn.execute(
            """
            UPDATE scans
            SET
                status = 'Failed',
                completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (scan_id,),
        )
        conn.commit()

        message = f"Scan failed: {str(exc)}"
        status = "error"

    finally:
        if client:
            client.close()

        conn.close()

    return render_scans_page(
        request,
        message=message,
        status=status,
        scan_output=scan_output,
    )


# ============================================================
# 9. FINDINGS MANAGEMENT
# ============================================================

@app.get("/findings", response_class=HTMLResponse)
def findings_page(request: Request):
    conn = get_db()

    findings = conn.execute("""
        SELECT
            findings.id,
            findings.scan_id,
            findings.tool,
            findings.template_id,
            findings.title,
            findings.severity,
            findings.matched_at,
            findings.description,
            findings.reference,
            findings.created_at,
            assets.name AS asset_name,
            assets.target
        FROM findings
        JOIN assets
            ON findings.asset_id = assets.id
        ORDER BY findings.id DESC
    """).fetchall()

    counts = conn.execute("""
        SELECT
            SUM(
                CASE WHEN LOWER(severity) = 'critical'
                THEN 1 ELSE 0 END
            ) AS critical,
            SUM(
                CASE WHEN LOWER(severity) = 'high'
                THEN 1 ELSE 0 END
            ) AS high,
            SUM(
                CASE WHEN LOWER(severity) = 'medium'
                THEN 1 ELSE 0 END
            ) AS medium,
            SUM(
                CASE WHEN LOWER(severity) = 'low'
                THEN 1 ELSE 0 END
            ) AS low
        FROM findings
    """).fetchone()

    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="findings.html",
        context={
            "findings": findings,
            "critical": counts["critical"] or 0,
            "high": counts["high"] or 0,
            "medium": counts["medium"] or 0,
            "low": counts["low"] or 0,
        },
    )


@app.get("/findings/{finding_id}", response_class=HTMLResponse)
def finding_detail(request: Request, finding_id: int):
    """Display detailed information for one security finding."""
    conn = get_db()

    finding = conn.execute(
        """
        SELECT
            findings.id,
            findings.scan_id,
            findings.tool,
            findings.template_id,
            findings.title,
            findings.severity,
            findings.matched_at,
            findings.description,
            findings.reference,
            findings.created_at,
            assets.name AS asset_name,
            assets.target
        FROM findings
        JOIN assets
            ON findings.asset_id = assets.id
        WHERE findings.id = ?
        """,
        (finding_id,),
    ).fetchone()

    conn.close()

    if finding is None:
        return HTMLResponse(
            content="<h1>Finding not found</h1>",
            status_code=404,
        )

    return templates.TemplateResponse(
        request=request,
        name="finding_detail.html",
        context={"finding": finding},
    )


# ============================================================
# 10. SCAN DETAILS
# ============================================================

@app.get("/scans/{scan_id}", response_class=HTMLResponse)
def scan_detail(request: Request, scan_id: int):
    conn = get_db()

    scan = conn.execute(
        """
        SELECT
            scans.id,
            scans.profile,
            scans.status,
            scans.started_at,
            scans.completed_at,
            assets.name AS asset_name,
            assets.target,
            scanners.name AS scanner_name,
            scanners.ip_address AS scanner_ip
        FROM scans
        JOIN assets
            ON scans.asset_id = assets.id
        JOIN scanners
            ON scans.scanner_id = scanners.id
        WHERE scans.id = ?
        """,
        (scan_id,),
    ).fetchone()

    if scan is None:
        conn.close()
        return HTMLResponse(
            content="<h1>Scan not found</h1>",
            status_code=404,
        )

    result = conn.execute(
        """
        SELECT
            tool,
            command,
            raw_output,
            exit_code,
            created_at
        FROM scan_results
        WHERE scan_id = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (scan_id,),
    ).fetchone()

    services = conn.execute(
        """
        SELECT
            port,
            protocol,
            state,
            service,
            product,
            version
        FROM discovered_services
        WHERE scan_id = ?
        ORDER BY port
        """,
        (scan_id,),
    ).fetchall()

    findings = conn.execute(
        """
        SELECT
            id,
            template_id,
            title,
            severity,
            matched_at,
            description,
            reference,
            created_at
        FROM findings
        WHERE scan_id = ?
        ORDER BY id DESC
        """,
        (scan_id,),
    ).fetchall()
################Compliance Assessment start##############
    # --------------------------------------------------------
    # Compliance assessment
    # --------------------------------------------------------
    compliance_assessment = conn.execute(
        """
        SELECT
            id,
            framework,
            benchmark,
            benchmark_level,
            assessment_scope,
            total_checks,
            passed_checks,
            failed_checks,
            not_applicable_checks,
            error_checks,
            score,
            created_at
        FROM compliance_assessments
        WHERE scan_id = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (scan_id,),
    ).fetchone()

    compliance_results = []

    if compliance_assessment:
        compliance_results = conn.execute(
            """
            SELECT
                control_id,
                title,
                status,
                severity,
                evidence,
                remediation,
                created_at
            FROM compliance_results
            WHERE assessment_id = ?
            ORDER BY control_id
            """,
            (compliance_assessment["id"],),
        ).fetchall()

################Compliance Assessment stop#########

    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="scan_detail.html",
        context={
            "scan": scan,
            "result": result,
            "services": services,
            "findings": findings,
	    "compliance_assessment": compliance_assessment,
            "compliance_results": compliance_results,
        },
    )


# ============================================================
# 11. AUTHENTICATION PROFILE MANAGEMENT
# ============================================================

@app.get("/auth-profiles", response_class=HTMLResponse)
def auth_profiles_page(request: Request):
    conn = get_db()

    assets = conn.execute("""
        SELECT id, name, target
        FROM assets
        WHERE status = 'Authorized'
        ORDER BY name
    """).fetchall()

    profiles = conn.execute("""
        SELECT
            authentication_profiles.id,
            authentication_profiles.name,
            authentication_profiles.auth_type,
            authentication_profiles.secret_file,
            authentication_profiles.status,
            assets.name AS asset_name,
            assets.target
        FROM authentication_profiles
        JOIN assets
            ON authentication_profiles.asset_id = assets.id
        ORDER BY authentication_profiles.id DESC
    """).fetchall()

    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="auth_profiles.html",
        context={
            "assets": assets,
            "profiles": profiles,
            "message": None,
            "status": None,
        },
    )


@app.post("/auth-profiles", response_class=HTMLResponse)
def add_auth_profile(
    request: Request,
    name: str = Form(...),
    asset_id: int = Form(...),
    auth_type: str = Form(...),
    secret_file: str = Form(...),
):
    allowed_types = {
        "basicauth",
        "bearertoken",
        "cookie",
        "header",
    }

    if auth_type not in allowed_types:
        message = "Unsupported authentication type."
        status = "error"

    elif not secret_file.startswith("/etc/openshield/secrets/"):
        message = (
            "Secret file must be located under "
            "/etc/openshield/secrets/."
        )
        status = "error"

    else:
        conn = get_db()

        asset = conn.execute(
            """
            SELECT id
            FROM assets
            WHERE id = ?
              AND status = 'Authorized'
            """,
            (asset_id,),
        ).fetchone()

        if not asset:
            message = "Selected asset is not authorized."
            status = "error"

        else:
            conn.execute(
                """
                INSERT INTO authentication_profiles (
                    name,
                    asset_id,
                    auth_type,
                    secret_file,
                    status
                )
                VALUES (?, ?, ?, ?, 'Enabled')
                """,
                (
                    name,
                    asset_id,
                    auth_type,
                    secret_file,
                ),
            )
            conn.commit()

            message = f"Authentication profile {name} added."
            status = "success"

        conn.close()

    conn = get_db()

    assets = conn.execute("""
        SELECT id, name, target
        FROM assets
        WHERE status = 'Authorized'
        ORDER BY name
    """).fetchall()

    profiles = conn.execute("""
        SELECT
            authentication_profiles.id,
            authentication_profiles.name,
            authentication_profiles.auth_type,
            authentication_profiles.secret_file,
            authentication_profiles.status,
            assets.name AS asset_name,
            assets.target
        FROM authentication_profiles
        JOIN assets
            ON authentication_profiles.asset_id = assets.id
        ORDER BY authentication_profiles.id DESC
    """).fetchall()

    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="auth_profiles.html",
        context={
            "assets": assets,
            "profiles": profiles,
            "message": message,
            "status": status,
        },
    )


# ============================================================
# 12. FUTURE MODULES
# ============================================================
#
# Planned:
#   - Credential-profile management UI
#   - Windows credentialed assessments
#   - CVE/package correlation
#   - Executive and technical reports
#   - User authentication and RBAC
#   - Strict SSH host-key verification
#   - Background scan job queue
#   - PostgreSQL support
#   - Finding lifecycle / remediation status
# ============================================================
