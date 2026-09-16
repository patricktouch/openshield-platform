#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"

VENV="/opt/openshield/venv"
LOCK_FILE="${REPO_ROOT}/backend/requirements.lock.txt"

if [[ "${EUID}" -ne 0 ]]; then
    echo "ERROR: run this script with sudo or as root." >&2
    exit 1
fi

if [[ ! -f "${LOCK_FILE}" ]]; then
    echo "ERROR: dependency snapshot not found:" >&2
    echo "  ${LOCK_FILE}" >&2
    exit 1
fi

echo "Creating OpenShield Python virtual environment..."
rm -rf "${VENV}"
python3 -m venv "${VENV}"

echo "Installing resolved OpenShield dependencies..."
"${VENV}/bin/python" -m pip install \
    --requirement "${LOCK_FILE}"

echo "Checking dependency consistency..."
"${VENV}/bin/python" -m pip check

echo
echo "OpenShield Python runtime provisioned successfully."
echo "Python: $("${VENV}/bin/python" --version)"
echo "Venv:   ${VENV}"
