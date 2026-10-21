# AI-GUIDE-001 - Existing Guided Assessment Implementation Discovery

Date: 2026-10-21
Result: PASS - implementation discovery
Feature branch: feature/ai-guided-assessment

## Scope

Identify the existing Guided Assessment implementation and compare the
inspected repository source with the deployed source files.

This result does not establish successful Gemini authentication, a successful
live Gemini response, or operational readiness of every catalog module.
Credential configuration remains uninspected.

Evidence consists of repository source extracts, Git output, runtime service
metadata, package-version output, and source-file comparisons.

## Repository and runtime baseline

- Local main was updated with git pull --ff-only origin main; Git reported
  already up to date.
- feature/ai-guided-assessment was created, pushed, and configured to track
  origin/feature/ai-guided-assessment.
- Runtime host: 10.0.18.45.
- openshield.service was active and running as user openshield.
- Working directory: /opt/openshield/backend.
- Configured interpreter: /opt/openshield/venv/bin/python.
- Service unit: /usr/lib/systemd/system/openshield.service.
- Service drop-in: /etc/systemd/system/openshield.service.d/10-runtime.conf.
- google-genai version 2.23.0 was installed for the configured interpreter,
  matching backend/requirements.lock.txt.
- backend/main.py imports genai using: from google import genai.

### Source comparison

backend/main.py matched the committed repository version after normalizing CRLF/LF
line endings. Both normalized SHA-256 values were:

f981f41653642764453c941667c59913f2c8090499200ff10770c6b2c9acdd8a

The runtime main.py raw SHA-256 was:

8002d279d89d97e73e0e569ee78ff430e2f67f33a80da4c728877c10723bf9eb

backend/templates/tools/guided_assessment.html matched exactly between the
committed repository version and runtime file. Both raw SHA-256 values were:

164115a2d29cdd5a929a9180294ca694a9885d97eee3776527e2ad5710330a26

These checks compare source files on disk.

## Request and rendering flow

1. GET /tools/guided-assessment is implemented by
   guided_assessment_page() in backend/main.py.
2. The GET handler selects assets with status = 'Authorized', orders them
   by name, and renders backend/templates/tools/guided_assessment.html.
   Loading this page does not invoke Gemini.
3. The asset dropdown displays name, target, and type; its value is asset ID.
4. Generate Assessment Plan calls generateAssessmentPlan() in the template.
   The browser checks for a nonempty goal and sends a JSON POST to
   /api/genai/guided-assessment containing asset_id and goal.
5. guided_assessment() in backend/main.py validates required input and calls
   build_asset_context() to retrieve database context for that asset.
6. The backend attempts get_genai_assessment_plan(asset_context, goal).
7. Returned module IDs are filtered against GUIDED_ASSESSMENT_CATALOG.
   The backend supplies each module's name, description, and tool mapping
   from that catalog.
8. The response contains asset, goal, recommended_assessments, guidance,
   and status = recommendation_ready.
9. The browser stores the response in currentPlan and displays the results.
   Names and descriptions come from the backend catalog. The explanation
   and provider label are rendered using innerText.
10. Approve Assessment Plan displays an alert. It does not submit an
    approval request or execute assessment tools.

## Context supplied to Gemini

| Context section | Fields |
| --- | --- |
| asset | id, name, type, target |
| services | Distinct recorded port, protocol, service combinations |
| existing_findings | Up to 20 title, severity, tool records ordered by descending finding ID |

The asset query also selects status, but the context builder does not return
it or require it to be Authorized.

The context does not explicitly include OS version, AD membership,
credential availability, scan timestamps, or raw scan output.
Service records have no explicit freshness filter.

## Existing Gemini integration

get_genai_assessment_plan() directly creates genai.Client() and calls
client.models.generate_content() using the configured model string
gemini-3.6-flash.

The inspected flow uses a Gemini-specific helper. No provider-selection
abstraction is present in this path. No API key is explicitly passed in
the shown helper; its actual credential source remains to be inspected.

The prompt contains the user's goal, the complete asset context object,
and approved module IDs. It asks for JSON containing recommended_assessments
and reason.

Prompt instructions prohibit shell commands, PowerShell commands,
exploitation instructions, and invented modules. Module IDs are additionally
filtered in code. The free-text explanation is not semantically checked
against those prompt instructions.

The helper strips Markdown code fences and parses response.text with
json.loads(). The call does not specify a structured response schema.
validate_guided_assessment_plan() filters catalog membership but does not
explicitly enforce a response schema, deduplicate the AI result, or require
a nonempty recommendation list.

## Declared assessment catalog

| Module | Tool mapping |
| --- | --- |
| network_discovery | nmap |
| vulnerability_scan | nuclei |
| web_assessment | web |
| windows_security | windows_agent |
| iis_security | windows_agent |
| cis_windows | windows_agent |
| linux_credentialed | credentialed_linux |
| cis_linux | cis_linux |

Catalog membership documents a declared capability. This discovery did not
validate each module's execution implementation.

## Error handling and fallback

- Missing asset_id or an empty goal produces HTTP 400 in the inspected handler.
- An unknown asset produces HTTP 404.
- Exceptions during the Gemini recommendation attempt are printed and trigger
  deterministic fallback logic. Errors elsewhere are not all covered by
  that exception handler.
- Fallback starts with network_discovery.
- Windows asset types add windows_security and cis_windows; recorded port
  80 or 443 also adds iis_security.
- Linux asset types add linux_credentialed and cis_linux; recorded port
  80 or 443 also adds web_assessment.
- Recorded port 80 or 443 adds vulnerability_scan.
- Fallback recommendations are deduplicated and filtered against the catalog.
- Fallback selection uses asset type and recorded ports, not the user's goal.
- The response identifies the path through guidance.provider and
  guidance.genai_used.
- A successful HTTP response can contain a fallback plan, so HTTP success
  alone does not establish Gemini success.
- The frontend displays a generic error for a non-success HTTP response.

## Persistence and execution

No plan database write is present in the inspected request path.
currentPlan holds the returned plan in the page's JavaScript memory.
The approval action is an alert-only placeholder.
The inspected flow does not execute scanners.

## Findings to carry into subsequent phases

1. The GET dropdown restricts assets to Authorized, but the inspected
   POST/context path does not recheck that status. Global authentication
   and middleware were outside this inspection.
2. An empty filtered recommendation list can still report genai_used = true.
3. Catalog execution capabilities, particularly Windows-agent and CIS
   mappings, require separate validation.
4. Context freshness and omitted OS, AD, and credential-availability details
   limit assessment precision.
5. Raw exception printing requires review before credentialed error testing.

## Next milestone

AI-GUIDE-002: inspect the existing service configuration-loading mechanism
and configure Gemini credentials securely on the server.

No API key was added or displayed, and no live Gemini test was performed
as part of this discovery.
