# Spec Delta

## ADDED Requirements

### Requirement: Inventory groups select capabilities
A host SHALL get exactly the capabilities of the inventory groups it is in: `moonlight_clients` for the
gaming subsystem, `agent_hosts` for the agent host, and the base system in both cases. A private inventory
that has only `moonlight_clients` SHALL keep working without an edit. [LOCAL] (AC-SKY-PROFILE)

#### Scenario: Gaming only
- **WHEN** the playbook runs for a host that is only in `moonlight_clients`
- **THEN** the base and gaming roles run, and no task of the agent host does

#### Scenario: Agents only
- **WHEN** the playbook runs for a host that is only in `agent_hosts`
- **THEN** the base and agent host roles run, no task of a gaming role does, and no gaming setting is needed

#### Scenario: Both
- **WHEN** a host is in both groups
- **THEN** all roles run, and the base role runs once

#### Scenario: Groups introduced on a running client
- **WHEN** the playbook with groups first runs on an up-to-date client that is only in `moonlight_clients`
- **THEN** it reports `changed=0` [HW] (AC-SKY-GROUPS)

## MODIFIED Requirements

### Requirement: Fixed role order
A full run SHALL apply `base` first, then `hardware`, `boot`, `moonlight`, `kiosk` and `power` on gaming
hosts, then `agent_host` on agent hosts. Each role SHALL be runnable on its own through a tag of the same
name. [LOCAL]

#### Scenario: Single role run
- **WHEN** an operator runs the playbook with `--tags kiosk`
- **THEN** only the kiosk role's tasks run
