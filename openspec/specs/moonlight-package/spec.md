# moonlight-package Specification

## Purpose
Defines how Moonlight Qt gets onto the client: built locally from upstream's pinned Debian packaging
recipe, because upstream publishes no amd64 Debian package and its AppImage lacks DRM/EGLFS, and
installed only after its checksum is verified.

## Requirements

### Requirement: Reproducible local package build
The build script SHALL produce exactly one `moonlight-qt_<version>-<revision>_amd64.deb` for Debian 13
from pinned commits of upstream's packaging recipe and of Moonlight Qt (default `v6.2.0`), with the
patches in `packaging/moonlight-qt/patches/` applied, and SHALL print its SHA-256 for the
inventory. A patched build SHALL carry a `moonlightos` revision suffix and SHALL fail if a patch
does not apply. [LOCAL] (AC-REPO-3)

#### Scenario: Successful build
- **WHEN** `scripts/build-moonlight-deb.sh` runs on a machine with git and Docker buildx
- **THEN** `artifacts/` contains one `moonlight-qt_6.2.0-1moonlightos5_amd64.deb` and the script prints a `moonlight_deb_sha256` line with its checksum

#### Scenario: Missing tool
- **WHEN** git or Docker is not installed
- **THEN** the script stops before cloning anything and names the missing tool

#### Scenario: Patch no longer applies
- **WHEN** a MoonlightOS patch does not apply to the checked-out Moonlight Qt source (for example after an upgrade)
- **THEN** the build fails with the package build's error, and no package is written to `artifacts/`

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

### Requirement: Quiet command-line stream launch
When Moonlight is started with the `stream` command, it SHALL draw only the MoonlightOS logo from
the boot theme centred on black (plain black without the file) until the stream starts, and no tool
bar, stage text, spinner or mouse cursor. Its dialogs SHALL still show, and the menu SHALL look as upstream.
[HW] (AC-KIOSK-CONSOLE-WAKE)

#### Scenario: Start app after a wake
- **WHEN** the console's start app runs `moonlight-qt stream <host> "Steam Big Picture"` after a wake
- **THEN** the TV goes from the loading screen to the logo on black, and then to Big Picture, with no Moonlight tool bar, text or mouse cursor in between

#### Scenario: Launch error
- **WHEN** the `stream` command fails, for example because the app name is wrong
- **THEN** Moonlight's error dialog shows over the black screen as before

#### Scenario: Logo missing
- **WHEN** `/usr/share/plymouth/themes/moonlightos/logo.png` does not exist (`boot_splash_enabled: false`)
- **THEN** the `stream` launch shows a plain black screen until the stream starts

#### Scenario: Stream from the menu
- **WHEN** the operator starts a stream from the Moonlight menu
- **THEN** Moonlight shows its usual "Starting ..." screen
