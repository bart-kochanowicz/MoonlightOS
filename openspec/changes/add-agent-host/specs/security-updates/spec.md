# Spec Delta

## Purpose

Defines which updates the machine installs without an operator and how it announces that it needs a
reboot, so that a machine that is always on does not stay on known vulnerabilities.

## ADDED Requirements

### Requirement: Automatic security updates
The machine SHALL install Debian's security updates every day without an operator, and SHALL NOT install
other updates that way. The locally built Moonlight package SHALL NOT be replaced. An inventory setting
SHALL turn automatic updates off. [LOCAL] for the configuration, [HW] for the behaviour

#### Scenario: Security update published
- **WHEN** Debian publishes a security update for an installed package
- **THEN** it is installed within two days, and the log names it

#### Scenario: Point release
- **WHEN** Debian publishes a point release without a security update for a package
- **THEN** that package is not updated automatically

### Requirement: Reboots are announced, never automatic
An automatic update SHALL NOT reboot the machine. When a reboot is needed, a login over SSH SHALL say so.
[LOCAL] for the configuration, [HW] for the message

#### Scenario: Kernel update
- **WHEN** a security update installs a new kernel
- **THEN** the machine keeps running, and the next SSH login shows that a reboot is needed
