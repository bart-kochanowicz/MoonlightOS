# Spec Delta

## Purpose

Defines how AI agents on the machine are started and followed from another computer: how T3 Code runs, who can reach
it, and who changes its version.

## ADDED Requirements

### Requirement: Background service of the agent user
On an agent host T3 Code SHALL run as a service of the agent user, start at boot without a login, and stay inside the
network rules and limits of that account. [LOCAL] for the configuration, [HW] for the behaviour (AC-SKY-T3-BOOT)

#### Scenario: After a reboot
- **WHEN** the machine has booted and nobody has logged in
- **THEN** T3 Code answers on the loopback address

#### Scenario: Gaming-only machine
- **WHEN** the playbook runs for a host that is not in `agent_hosts`
- **THEN** T3 Code is not installed

### Requirement: Reached through SSH only
T3 Code SHALL listen on the loopback address and SHALL be reachable from another computer only through an SSH
connection to the agent user. T3 Connect SHALL be off, and the agent user SHALL NOT be able to turn it on. [LOCAL]
for the configuration, [HW] for the behaviour (AC-SKY-T3-REMOTE)

#### Scenario: Laptop
- **WHEN** the operator connects over SSH with a key that is in the inventory and pairs once
- **THEN** T3 Code works on the laptop, at home and over the VPN

#### Scenario: Device at home
- **WHEN** another device at home opens T3 Code's port at the machine's address
- **THEN** no connection is established

#### Scenario: Agent turns on T3 Connect
- **WHEN** a process of the agent user asks T3 Code to connect to T3 Connect
- **THEN** T3 Code refuses

### Requirement: No usage data
T3 Code SHALL NOT send product usage data, and the agent user SHALL NOT be able to change that. [LOCAL]

#### Scenario: Installed policy
- **WHEN** the playbook has run
- **THEN** the policy that T3 Code loads turns telemetry off, and only root can write it

### Requirement: Verified first installation
The playbook SHALL install one exact version of T3 Code, compared with a checksum from this repository, and SHALL stop
when it does not match. It SHALL do so only where T3 Code is not installed yet. [LOCAL] for the configuration, [HW] for
the second run (AC-ANSIBLE-IDEMPOTENT)

#### Scenario: Newer version on the machine
- **WHEN** T3 Code has updated itself and the playbook runs again
- **THEN** the version stays, nothing is restarted, and the run reports `changed=0`

#### Scenario: Changed download
- **WHEN** the archive does not match the recorded checksum
- **THEN** the run fails before anything of it is executed

### Requirement: Running work is not interrupted by the playbook
The playbook SHALL NOT restart a running T3 Code. When a changed setting needs a restart, it SHALL say so. [LOCAL]

#### Scenario: Changed policy
- **WHEN** the playbook changes the policy while an agent works
- **THEN** the agent keeps working, and the run prints the command that applies the change

### Requirement: Updates keep the data
An update of T3 Code SHALL keep threads and settings. The documentation SHALL say how to save the data before an
update, and how to return to the previous version with it. [HW] (AC-SKY-T3-UPDATE)

#### Scenario: Update
- **WHEN** the operator updates T3 Code from the laptop or with `t3 update`
- **THEN** existing threads and settings are there afterwards

#### Scenario: Return to the previous version
- **WHEN** the operator follows the documented steps with the data saved before the update
- **THEN** the previous version runs with the threads of that moment

### Requirement: Work goes on without the laptop
A running agent task SHALL continue when the SSH connection ends, and when a gaming session starts or ends. What happens
to it at a reboot SHALL be documented from an observation. [HW] (AC-SKY-T3-PERSIST, AC-SKY-T3-REBOOT)

#### Scenario: Laptop sleeps
- **WHEN** the operator starts a task and closes the laptop
- **THEN** the task goes on, and its result is there at the next connection

### Requirement: Sign-ins are made on the machine by a person
The playbook SHALL NOT handle a password, token or login of GitHub or a model provider, and SHALL NOT fail when one is
missing. The documentation SHALL describe each sign-in and how to revoke it. [LOCAL]

#### Scenario: New machine
- **WHEN** the playbook has run on a new machine
- **THEN** T3 Code runs, and no agent is signed in

### Requirement: Removal is documented
The documentation SHALL describe how to remove T3 Code with and without its data. The console and the agent account
SHALL work without it. [LOCAL]

#### Scenario: Service removed
- **WHEN** the operator follows the removal steps
- **THEN** T3 Code no longer runs or starts at boot, and the console is not affected
