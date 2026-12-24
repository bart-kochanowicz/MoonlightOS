# Spec Delta

## Purpose

Defines the tools AI agents find in their account: which versions, where they come from, and how containers
run without giving agents rights over the machine.

## ADDED Requirements

### Requirement: Tools for the repositories
On an agent host the agent user SHALL find Git, a container engine, Node.js, pnpm, uv, the GitHub CLI,
ShellCheck and the OpenSpec CLI, enough to run the checks of the owner's repositories without `sudo`. [LOCAL]
for the configuration, [HW] for the behaviour (AC-SKY-TOOLCHAIN)

#### Scenario: Checks of this repository
- **WHEN** the agent user clones this repository, installs `requirements-dev.txt` and runs `scripts/validate.sh`
- **THEN** it ends with `All local checks passed.` and no check is skipped

#### Scenario: Gaming-only machine
- **WHEN** the playbook runs for a host that is not in `agent_hosts`
- **THEN** none of these tools is installed

### Requirement: Pinned and verified versions
Tools that do not come from Debian SHALL be installed at exact versions set in this repository. Downloaded
binaries SHALL be compared with checksums from this repository, and a mismatch or a missing checksum SHALL stop
the installation. A second playbook run SHALL report `changed=0`. [LOCAL] for the configuration, [HW] for the
second run (AC-ANSIBLE-IDEMPOTENT)

#### Scenario: Changed download
- **WHEN** a downloaded tool does not match its recorded checksum
- **THEN** the installation fails and the tool is not installed

#### Scenario: Version without a checksum
- **WHEN** a change raises a version and leaves out its checksum for x86-64
- **THEN** `scripts/validate.sh` fails

### Requirement: A repository's own versions come first
When a repository pins a tool in its `aqua.yaml`, the agent user SHALL get that version inside the repository
and the machine's default elsewhere. [HW] (AC-SKY-TOOLCHAIN)

#### Scenario: Repository with its own pins
- **WHEN** the agent user calls `uv` inside a repository whose `aqua.yaml` names another version
- **THEN** that version runs, and it is downloaded first if it is missing

### Requirement: Containers without root
Containers SHALL run in the agent user's own rootless engine. No container service of root SHALL run or be
startable by a connection, and the agent user SHALL have access to no container socket but its own. The `docker`
command SHALL use the agent user's engine. [LOCAL] for the configuration, [HW] for the behaviour
(AC-SKY-AGENT-USER, AC-SKY-EGRESS)

#### Scenario: Docker command
- **WHEN** the agent user runs `docker run` for a public image
- **THEN** the container runs under the agent user's IDs, inside its memory limit

#### Scenario: Device at home
- **WHEN** a process in a container of the agent user connects to a device at home, on any container network
- **THEN** the connection is refused

#### Scenario: Published port
- **WHEN** a container publishes a port on all addresses
- **THEN** the port answers on the machine and through an SSH port forward, and not from the home network

### Requirement: Same tools in every kind of session
Login shells, commands over SSH and the agent user's services SHALL find the same tools and the same container
engine. Other accounts SHALL NOT be affected. [LOCAL] for the configuration, [HW] for the behaviour

#### Scenario: Service without a login
- **WHEN** a service of the agent user calls `node` and `docker`
- **THEN** it gets the same versions and the same engine as an SSH session

#### Scenario: Other accounts
- **WHEN** the administrator or the kiosk user logs in or runs a service
- **THEN** their environment is the same as before

### Requirement: No credentials
The toolchain SHALL be installed and usable for public repositories without any credential, and SHALL NOT place
one on the machine. [LOCAL]

#### Scenario: Fresh account
- **WHEN** the playbook has run on a new machine
- **THEN** the agent user's home holds no token, key or login, and the tools work with public repositories
