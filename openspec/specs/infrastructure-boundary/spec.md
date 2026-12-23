# infrastructure-boundary Specification

## Purpose
Defines what Skylab may assume about the network and the shared services that the homelab repository
owns, and how the two integrate, so that either side can change without breaking or blocking the other.

## Requirements

### Requirement: Provisioning without the homelab repository
Skylab SHALL be provisioned from its own repository and a private inventory. A run SHALL NOT need a
checkout of the homelab repository, access to its state, or credentials for its infrastructure. [LOCAL]

#### Scenario: Fresh workstation
- **WHEN** an operator clones only this repository, installs its requirements and fills in the private inventory
- **THEN** the playbook has every input it needs

#### Scenario: Kubernetes cluster down
- **WHEN** the homelab's cluster is not running and the playbook runs against the client
- **THEN** the run does not fail because of it

### Requirement: Infrastructure values come from the inventory
Every value that the homelab owns and Skylab uses (names, addresses, MAC addresses, URLs, credentials)
SHALL be an inventory variable. Its real value SHALL be only in the git-ignored inventory. An optional
integration SHALL be off when its variable is empty. [LOCAL] (AC-REPO-2)

#### Scenario: Integration not configured
- **WHEN** the variable of an optional integration, such as the Home Assistant webhook, is empty
- **THEN** the playbook succeeds and installs nothing that uses it

#### Scenario: Client moves to another network
- **WHEN** the homelab moves the client to another network
- **THEN** only values in the private inventory change

### Requirement: No network infrastructure on the client
Skylab SHALL NOT run a VPN server or client, tag VLANs, or publish a service to the Internet, and
SHALL leave the client's addressing to DHCP. Changing this SHALL need a separate decision recorded in
an OpenSpec change. [LOCAL]

#### Scenario: Access from outside
- **WHEN** an authorised VPN client connects to the client over SSH
- **THEN** the VPN, the route and the firewall rule come from the homelab, and the client only sees an SSH connection

#### Scenario: Interface configuration after a playbook run
- **WHEN** the playbook has run
- **THEN** the client's network interface configuration is the one the Debian installation made

### Requirement: No shared subnet assumed
A new function that reaches the TV, the gaming PC or Home Assistant SHALL work when they are on other
subnets, or SHALL document the dependency and offer a setting for a routed alternative. The existing
broadcast that wakes the TV SHALL be documented as such a dependency. [LOCAL] for the documentation and
settings, [HW] for the behaviour

#### Scenario: Gaming PC on another subnet
- **WHEN** the gaming PC is on another VLAN than the client
- **THEN** waking it and streaming use its address or DNS name, not a broadcast or discovery

#### Scenario: Reader looks for layer 2 dependencies
- **WHEN** someone plans the client's move to another network
- **THEN** the architecture document lists every function that needs the TV on the client's network

### Requirement: Documented integration contracts
Each integration with the homelab SHALL be documented with its owner on each side, its direction and
format, its inputs, and what happens when the other side is unavailable. A change to a contract SHALL
keep the old form working until the other side has moved. [LOCAL]

#### Scenario: New field in an event
- **WHEN** Skylab adds a field to an event that Home Assistant receives
- **THEN** an automation that reads only the existing fields keeps working unchanged

#### Scenario: Work needed in the homelab repository
- **WHEN** a Skylab phase needs a change in the homelab repository
- **THEN** the roadmap names it as a dependency of that phase, and Skylab's side stays off until it is available

### Requirement: Shared services are not required to run
Gaming, SSH and local services SHALL keep working when a homelab service that receives data from the
client (Home Assistant, monitoring, logging, backups) is unavailable. [HW]

#### Scenario: Home Assistant down
- **WHEN** Home Assistant does not answer and the operator starts to play
- **THEN** the stream starts, and the journal shows the failed event
