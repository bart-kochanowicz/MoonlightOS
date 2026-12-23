# platform-identity Specification

## Purpose
Defines which names belong to the Skylab platform and which to the MoonlightOS gaming subsystem, so
that the project can grow and be renamed without breaking the running client or its integrations.

## Requirements

### Requirement: Platform and subsystem names
The repository SHALL present Skylab as the platform that provisions the whole machine, and MoonlightOS
as its gaming subsystem. A document that describes the machine as a whole SHALL use Skylab; one that
describes the console, the kiosk or streaming SHALL use MoonlightOS. [LOCAL]

#### Scenario: Reader opens the README
- **WHEN** someone opens the repository's front page
- **THEN** the first section names Skylab and its purpose, and MoonlightOS is introduced as the gaming subsystem with its logo

#### Scenario: Capability not built yet
- **WHEN** a document mentions a planned capability, such as always-on operation or AI agents
- **THEN** it says that the capability is planned and links to the roadmap

### Requirement: Gaming identifiers are stable
Identifiers that the client or an external system depends on SHALL keep their MoonlightOS or Moonlight
names: commands, systemd units, journal identifiers, paths, environment variables, the Plymouth theme,
the package revision, the inventory group, the HDMI input name and the webhook contract. Renaming one
SHALL need its own change with a migration. [LOCAL]

#### Scenario: Operator uses a known command
- **WHEN** the platform has been renamed and the operator runs `sudo moonlightos-diag` or `journalctl -t moonlight-kiosk`
- **THEN** the command works as before the rename

#### Scenario: Existing private inventory
- **WHEN** the playbook runs with a private inventory written before the rename
- **THEN** the `moonlight_clients` group and its variables still apply, with no edit to the inventory

#### Scenario: Search and replace
- **WHEN** a change replaces MoonlightOS with Skylab in an identifier listed here without a migration
- **THEN** the change is rejected in review

### Requirement: Identity changes do not reach the client
A change that only renames or redescribes the project SHALL leave everything the playbook deploys
unchanged, so it SHALL NOT edit `ansible/`, `packaging/` or `scripts/`.
[LOCAL] for the files, [HW] for the client (AC-REPO-4)

#### Scenario: Files of an identity change
- **WHEN** the branch of an identity change is compared with `main`
- **THEN** no file under `ansible/`, `packaging/` or `scripts/` differs

#### Scenario: First playbook run after an identity change
- **WHEN** the playbook runs on a client that was up to date before the change was merged
- **THEN** the run reports `changed=0 failed=0` and the kiosk is not restarted

### Requirement: Independent identity migrations
The repository name, the client's hostname and its network identity (DNS name, address reservation,
network) SHALL be changed separately. None of them SHALL require another to have happened. [LOCAL]

#### Scenario: Repository renamed first
- **WHEN** the GitHub repository is renamed while the client keeps its hostname, DNS name and address
- **THEN** provisioning and remote access work with the unchanged private inventory

#### Scenario: Host name chosen
- **WHEN** the owner picks a new name for the machine
- **THEN** the name is set in the private inventory and appears in no tracked file

### Requirement: History is preserved
The project SHALL continue in the same GitHub repository, so that commits, pull requests and issues are
kept. Archived OpenSpec changes and recorded test results SHALL keep their original wording. [LOCAL]

#### Scenario: Old links after the rename
- **WHEN** someone opens a pull request or clone URL that uses the old repository name
- **THEN** GitHub redirects to the renamed repository

#### Scenario: Archived change mentions MoonlightOS
- **WHEN** the identity change is reviewed
- **THEN** no file under `openspec/changes/archive/` has been edited
