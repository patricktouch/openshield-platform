# OpenShield Platform

OpenShield is a capstone security assessment platform.

This repository is being reconstructed from an RPM supplied by Anshuman, a team member so that development can move to a transparent, source-controlled workflow.

## Repository goals

- Preserve recovered source with provenance.
- Reproduce deployment on a clean CentOS Stream 10 VM.
- Document missing runtime and packaging assumptions.
- Move development to issue -> branch -> pull request -> review -> merge.
- Build future RPM releases from reviewed source commits.

## Current status

The supplied RPM has been statically analyzed and successfully installed on a clean CentOS Stream 10 VM.

Application runtime configuration and dependency reconstruction are still in progress.

## Provenance

Original RPM:

`openshield-server-1.0.0-1.el10.noarch.rpm`

SHA-256:

`e7ab76cf948961e0fe97207eff2f2276910e0b25473bd70e7a6457562bdb9a83`

The RPM is unsigned. Repository attribution and licensing are still being verified with the original author.

## Security

Do not commit:

- API keys
- SSH private keys
- tokens
- runtime databases
- real scan data
- VM images
- generated environment files
