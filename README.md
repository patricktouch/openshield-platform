<p align="center">
  <img src="docs/images/openshield-logo.png" alt="OpenShield logo" width="180">
</p>

<h1 align="center">OpenShield</h1>

<p align="center"><strong>Every organization deserves a fighting chance.</strong></p>

<p align="center">
  A capstone security assessment platform for organizations with limited security resources.
</p>

<p align="center">
  <a href="https://openshield.net">Project website</a> ·
  <a href="https://www.ischool.berkeley.edu/programs/mics/capstone/2026c-fall/openshield-guided-security-assessment-organizations-without">Berkeley capstone project</a> ·
  <a href="mailto:contact@openshield.net">Contact the team</a>
</p>

## Why OpenShield

Small organizations carry significant security responsibilities with limited staff, time, and budget. Their systems support people and services their communities depend on.

OpenShield brings assessment tools, information about systems, and understandable findings into a shared workflow. Our goal is to help resource-constrained organizations see what needs attention and work toward practical improvements.

**Project stage:** Working capstone platform with 14 V2 features implemented and demonstrated by the development team. The recorded demonstration and mini-rig assembly guide are available on the project website. Pilot deployments and assessments are coordinated with the OpenShield team using the draft lab setup runbook.

- **Mini-rig assembly guide:** [View and download the PDF](https://openshield.net/#build).

## See OpenShield in practice

### Recorded capstone demonstration

Watch the OpenShield capstone demonstration and see the platform in action.

**[Watch the demo on openshield.net](https://openshield.net/#demo)** · [Watch on YouTube](https://youtu.be/4UtrfnNkghI)

### Lab-results example

The results view connects assessment checks and findings to the systems being assessed. It keeps the finding source, severity, and detected services visible so a reviewer can understand the context.

<p align="center">
  <a href="docs/images/openshield-lab-results.png">
    <img src="docs/images/openshield-lab-results.png" alt="OpenShield lab results showing assessment check statuses, security findings, finding sources, and detected services." width="900">
  </a>
</p>

*Example from the OpenShield lab. This captured view distinguishes failed checks from checks that returned an error. Its remediation-progress panel is a placeholder.*

[Open the full-size results image](docs/images/openshield-lab-results.png)

## V1 foundation and V2 capabilities

### V1: Documented lab validation

The project's foundational lab demonstrations include:

- Nmap discovery and repeatability.
- Nuclei vulnerability assessment.
- Credentialed Linux assessment over SSH.
- Authenticated Nuclei assessment.

### V2: Implemented and demonstrated features

The development team has implemented and demonstrated 14 V2 features, organized into four groups:

| Capability group | Features |
| --- | --- |
| Access & Visibility | Role-Based Access (Admin, IT, Analyst, Management); Asset Discovery. |
| Security Assessments | OS Vulnerability Scanning; Web Server Vulnerability Scanning; SSL/TLS Scanning; Credentialed Assessment; CIS Benchmark Review; File Security Analyzer. |
| Findings & Remediation | Findings History; Executive Reports for Management; Remediation of Limited or Selected Approved Gaps. |
| AI & Security Investigation | AI Attack Path and Attack Flow; AI War Room; Device Breach Investigation. |

[Explore the V1 foundation and V2 capabilities](https://openshield.net/#status) on the project website.

The V1 lab records and V2 team demonstrations describe the project's development progress. Broader environment validation and nonprofit pilot testing are the next phase. Coordinate the source revision, package, and setup for a pilot with the OpenShield team.

## The physical demonstration rig

The OpenShield mini-rig gives the project a portable physical setting for demonstrations. It combines computing and network equipment in a 3D-printed enclosure.

<p align="center">
  <a href="docs/images/openshield-mini-rig.png">
    <img src="docs/images/openshield-mini-rig.png" alt="OpenShield demonstration rig with a mini PC, patch panel, firewall, and switch in a white and blue printed enclosure." width="700">
  </a>
</p>

*The capstone demonstration hardware. [View the mini-rig assembly guide](https://openshield.net/#build).*

## Project direction

Our goal is a connected security workflow:

**Discover → Assess → Prioritize → Remediate → Verify → Report**

Guided assessment, remediation, verification, and reporting are areas of ongoing development. We distinguish demonstrated lab behavior from the broader lifecycle we are building toward.

## Explore the project

- **Project overview and current materials:** [openshield.net](https://openshield.net).
- **V1 foundation and V2 capabilities:** [Explore the platform](https://openshield.net/#status).
- **Pilot lab setup:** [Draft lab setup runbook](docs/deployment/OpenShield_M70q_Lab_Replication_Runbook.md). Setup is coordinated with the OpenShield team.
- **Mini-rig assembly guide:** [View and download the PDF](https://openshield.net/#build).
- **Recorded demonstration:** [Watch the OpenShield capstone demo](https://openshield.net/#demo).
- **Questions or interest in the nonprofit pilot:** [contact@openshield.net](mailto:contact@openshield.net).

## Contributing

We welcome discussion of documentation improvements, reproducible bug reports, and focused code changes. Describe the proposed change, work on a feature branch, and submit a pull request for review. Include the steps used to validate behavior and any known limitations.

Use systems you own or have explicit permission to assess. Keep credentials, API keys, SSH private keys, tokens, runtime databases, real scan data, VM images, and generated environment files out of commits. Use sanitized lab examples in public reports.

## Team and academic context

OpenShield is a Fall 2026 capstone project in the Master of Information and Cybersecurity (MICS) program at the UC Berkeley School of Information.

- [Patrick Touch](https://www.linkedin.com/in/patrick-touch/)
- [Anshuman Sachdeva](https://www.linkedin.com/in/anshuman-sachdeva-00090/)
- [Herbert Thomas](https://www.linkedin.com/in/herbert-thomas/)

## Project history and licensing

This repository continues the team's capstone implementation, initially distributed as an RPM. Its original package details and reconstruction history are retained in [Project provenance](docs/PROJECT_PROVENANCE.md).

Repository attribution and licensing are still being finalized.
