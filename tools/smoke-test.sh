#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${OPENSHIELD_BASE_URL:-http://127.0.0.1:8443}"

echo "OpenShield Test"
echo "Target: ${BASE_URL}"
echo

echo "[1/4] Checking service state..."
systemctl is-active --quiet openshield
echo "PASS: openshield.service is active"

echo "[2/4] Checking listener..."
if ss -lnt | grep -q '0\.0\.0\.0:8443'; then
    echo "FAIL: OpenShield is listening on all IPv4 interfaces." >&2
    exit 1
fi

if ! ss -lnt | grep -q '127\.0\.0\.1:8443'; then
    echo "FAIL: expected loopback listener was not found." >&2
    exit 1
fi

echo "PASS: listener is restricted to 127.0.0.1:8443"

echo "[3/4] Checking health endpoint..."
health_response="$(curl --fail --silent "${BASE_URL}/health")"

if [[ "${health_response}" != '{"status":"healthy"}' ]]; then
    echo "FAIL: unexpected health response: ${health_response}" >&2
    exit 1
fi

echo "PASS: /health returned healthy"

echo "[4/4] Checking dashboard..."
dashboard_status="$(
    curl --silent \
         --output /dev/null \
         --write-out '%{http_code}' \
         "${BASE_URL}/"
)"

if [[ "${dashboard_status}" != "200" ]]; then
    echo "FAIL: dashboard returned HTTP ${dashboard_status}" >&2
    exit 1
fi

echo "PASS: dashboard returned HTTP 200"

echo
echo "OpenShield Test: PASS"
