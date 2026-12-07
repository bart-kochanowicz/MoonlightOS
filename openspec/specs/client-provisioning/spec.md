# client-provisioning Specification

## Purpose
Defines what one run of the MoonlightOS playbook guarantees on a client: which targets it accepts, the
preconditions it checks before changing anything, the order it applies, and that repeated runs change
nothing.

## Requirements

### Requirement: Supported target only
The playbook SHALL refuse to configure a host that is not Debian 13 on x86-64, and SHALL fail with a
message naming the distribution, version and architecture it found. [LOCAL]

#### Scenario: Wrong distribution
- **WHEN** the playbook runs against a host reporting Debian 12, or any non-Debian distribution
- **THEN** the run fails in the first role, before any package is installed, and the message names the found distribution and version

#### Scenario: Supported host
- **WHEN** the playbook runs against Debian 13 on x86-64
- **THEN** the target check passes and the remaining tasks run

### Requirement: Fixed role order
A full run SHALL apply base, hardware, moonlight and kiosk in that order, and each role SHALL be
runnable on its own through a tag of the same name. [LOCAL]

#### Scenario: Single role run
- **WHEN** an operator runs the playbook with `--tags kiosk`
- **THEN** only the kiosk role's tasks run

### Requirement: Firmware source precondition
Before installing graphics packages, the playbook SHALL check that the Intel graphics firmware is
installable, and SHALL fail with an instruction to enable the `non-free-firmware` APT component if
it is not. [LOCAL]

#### Scenario: non-free-firmware missing
- **WHEN** the client's APT sources do not include `non-free-firmware`
- **THEN** the run fails before any graphics package is installed, and the message says to add the component and run `apt update`

### Requirement: Idempotent runs
A second playbook run on an unchanged client SHALL report `changed=0` and `failed=0`, a `--check
--diff` run after it SHALL show no diff, and the second run SHALL NOT restart the kiosk service.
[HW] (AC-ANSIBLE-IDEMPOTENT)

#### Scenario: Second run
- **WHEN** the playbook runs twice in a row with no configuration change in between
- **THEN** the second run's recap shows `changed=0 failed=0` for the client
- **AND** `NRestarts` and `ActiveEnterTimestamp` of the kiosk service are the same as before the run

### Requirement: Maintenance mode is respected
While the client is in maintenance mode, a playbook run SHALL NOT start or restart the kiosk, and
SHALL print a note saying how to leave maintenance mode. [HW]

#### Scenario: Run during maintenance
- **WHEN** the maintenance flag exists on the client and the playbook changes a kiosk setting
- **THEN** the kiosk stays stopped and the run output tells the operator to run `sudo moonlightos-maintenance off`

### Requirement: Failed runs still apply notified handlers
When a playbook run fails, the handlers notified by tasks that changed something before the failure
SHALL still run, so that a configuration file written in that run is never left unapplied. [LOCAL]
for the configuration, [HW] for the behaviour

#### Scenario: Run fails after the base role
- **WHEN** the base role writes a new SSH drop-in and a later role fails, for example on a missing package checksum
- **THEN** sshd is reloaded before the run ends, and the run still reports the failure

#### Scenario: Next run after a fix
- **WHEN** the cause of the failure is fixed and the playbook runs again
- **THEN** the services configured in the failed run are already using their new configuration
