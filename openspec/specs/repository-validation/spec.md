# repository-validation Specification

## Purpose
Defines the checks a change must pass without the hardware, locally and in CI, and the repository
rules those checks protect, so that agents and humans use the same definition of a valid change.

## Requirements

### Requirement: One local validation entry point
`scripts/validate.sh` SHALL run every desk check: bash syntax and shellcheck on all shell scripts,
yamllint, the agent setup check, the address check, OpenSpec validation, inventory parsing, the
playbook syntax check, the offline template render test, and ansible-lint. It SHALL exit non-zero if
any check fails. [LOCAL] (AC-REPO-1)

#### Scenario: All checks pass
- **WHEN** `scripts/validate.sh` runs on a clean checkout with every tool installed
- **THEN** it prints `All local checks passed.` and exits 0

#### Scenario: One check fails
- **WHEN** any single check fails
- **THEN** the script still runs the remaining checks, reports how many failed, and exits 1

#### Scenario: Tool not installed
- **WHEN** an optional tool (shellcheck, yamllint, ansible-lint, openspec) is missing, or installed but not runnable
- **THEN** that check is reported as skipped and does not fail the run

### Requirement: Template variants rendered offline
The template render test SHALL render the kiosk, hardware and base templates for the `kms`, `kms` with
DRM renderer and a named output, and `cage` variants, without a target host, and SHALL fail if a
rendered file contradicts its variant. [LOCAL] (AC-REPO-1)

#### Scenario: cage variant
- **WHEN** the render test renders the `cage` variant
- **THEN** the rendered kiosk environment has no `QT_QPA_PLATFORM=eglfs`, and the unit still runs as the kiosk user with `Restart=always` and `Conflicts=getty@tty1.service`

### Requirement: CI runs the same checks with nothing skipped
Every pull request and every push to `main` SHALL run `scripts/validate.sh` in CI with all optional
tools installed. [LOCAL]

#### Scenario: Pull request
- **WHEN** a pull request is opened or updated
- **THEN** the `validate` check runs `scripts/validate.sh` and fails the PR if the script fails

### Requirement: Provider-neutral agent setup
The repository SHALL keep one instruction file for coding agents, `AGENTS.md`, imported by
`CLAUDE.md`, and every shared skill in `.agents/skills/` SHALL have a working link in
`.claude/skills/`. Validation SHALL fail otherwise. [LOCAL]

#### Scenario: Skill added without a Claude link
- **WHEN** a new skill directory is added under `.agents/skills/` without a matching link
- **THEN** `scripts/validate.sh` fails and prints the `ln -s` command that fixes it

### Requirement: No real addresses or secrets in the repository
The repository SHALL contain no real IP addresses, hostnames, users, keys or secrets. Examples SHALL
use the RFC 5737 ranges 192.0.2.0/24 and 198.51.100.0/24, and the real inventory SHALL stay
git-ignored. `scripts/validate.sh` SHALL enforce the IPv4 part of this rule. [LOCAL] (AC-REPO-2)

#### Scenario: Address check
- **WHEN** `scripts/validate.sh` runs and no tracked or new file has an IPv4 address outside 192.0.2.0/24, 198.51.100.0/24, 127.0.0.0/8 or 0.0.0.0
- **THEN** the address check passes

#### Scenario: Real address added
- **WHEN** a tracked or new file that is not git-ignored contains a private (RFC 1918) address
- **THEN** `scripts/validate.sh` reports that file and line and exits 1

#### Scenario: Real inventory
- **WHEN** the git-ignored `ansible/inventory/hosts.yml` contains the client's real address
- **THEN** the address check ignores it
