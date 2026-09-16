# ============================================================
# OpenShield Agent Configuration
# ============================================================

$OpenShieldPath = "C:\ProgramData\OpenShield"
$ConfigPath = "$OpenShieldPath\agent-config.json"

# Create OpenShield directory if it does not exist
if (-not (Test-Path $OpenShieldPath)) {
    New-Item -ItemType Directory -Path $OpenShieldPath -Force | Out-Null
}

# ------------------------------------------------------------
# Load existing configuration
# ------------------------------------------------------------

if (Test-Path $ConfigPath) {

    try {
        $Config = Get-Content $ConfigPath -Raw | ConvertFrom-Json

        $OpenShieldServer = $Config.server_url
        $AgentToken = $Config.agent_token

        Write-Host "OpenShield configuration loaded."
        Write-Host "Server: $OpenShieldServer"
    }
    catch {
        Write-Host "Unable to read OpenShield configuration."
        Write-Host "Configuration will be recreated."

        Remove-Item $ConfigPath -Force -ErrorAction SilentlyContinue
    }
}

# ------------------------------------------------------------
# First-run configuration
# ------------------------------------------------------------

if (-not (Test-Path $ConfigPath)) {

    Write-Host ""
    Write-Host "========================================"
    Write-Host "       OpenShield Agent Setup"
    Write-Host "========================================"
    Write-Host ""

    $OpenShieldServer = Read-Host `
        "Enter OpenShield Server URL (example http://10.0.0.66:8443)"

    $AgentToken = Read-Host `
        "Enter OpenShield Windows Agent Token"

    $Config = @{
        server_url = $OpenShieldServer
        agent_token = $AgentToken
    }

    $Config |
        ConvertTo-Json |
        Set-Content $ConfigPath

    Write-Host ""
    Write-Host "OpenShield configuration saved."
    Write-Host ""
}

# ------------------------------------------------------------
# Validate configuration
# ------------------------------------------------------------

if ([string]::IsNullOrWhiteSpace($OpenShieldServer)) {
    Write-Error "OpenShield server URL is missing."
    exit 1
}

if ([string]::IsNullOrWhiteSpace($AgentToken)) {
    Write-Error "OpenShield agent token is missing."
    exit 1
}
