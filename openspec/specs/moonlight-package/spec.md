# moonlight-package Specification

## Purpose
Defines how Moonlight Qt gets onto the client: built locally from upstream's pinned Debian packaging
recipe, because upstream publishes no amd64 Debian package and its AppImage lacks DRM/EGLFS, and
installed only after its checksum is verified.

## Requirements

### Requirement: Reproducible local package build
The build script SHALL produce exactly one `moonlight-qt_<version>-<revision>_amd64.deb` for Debian 13
from a pinned commit of upstream's packaging recipe and a pinned Moonlight Qt tag (default `v6.2.0`),
and SHALL print its SHA-256 in a form that can be pasted into the inventory. [LOCAL] (AC-REPO-3)

#### Scenario: Successful build
- **WHEN** `scripts/build-moonlight-deb.sh` runs on a machine with git and Docker buildx
- **THEN** `artifacts/` contains one `moonlight-qt_6.2.0-1_amd64.deb` and the script prints a `moonlight_deb_sha256` line with its checksum

#### Scenario: Missing tool
- **WHEN** git or Docker is not installed
- **THEN** the script stops before cloning anything and names the missing tool

### Requirement: Checksum-verified install
The playbook SHALL install Moonlight Qt only from the locally built package, and only when the
configured SHA-256 is a 64-character lowercase hex value that matches the file on the controller.
[LOCAL]

#### Scenario: Checksum not set
- **WHEN** the playbook runs with an empty or malformed `moonlight_deb_sha256`
- **THEN** the run fails before copying anything and tells the operator to run the build script for the value

#### Scenario: Checksum mismatch
- **WHEN** the package in `artifacts/` does not match the configured checksum, or is missing
- **THEN** the run fails before copying the package to the client

### Requirement: Kiosk runtime dependencies present
After installation, the client SHALL have the Qt EGLFS platform plugin with its KMS integration and at
least one font, and the run SHALL fail if either EGLFS plugin file is missing. [LOCAL]

#### Scenario: Plugin missing
- **WHEN** the Qt EGLFS KMS integration plugin is not on the client after the packages are installed
- **THEN** the run fails and names the missing plugin path
