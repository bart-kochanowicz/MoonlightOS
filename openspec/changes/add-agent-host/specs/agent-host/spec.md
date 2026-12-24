# Spec Delta

## Purpose

Defines the boundary in which AI agents and their tools run: one unprivileged account, what it can reach
on the machine and on the network, and how much of the machine it may use.

## ADDED Requirements

### Requirement: Unprivileged agent account
A host in the group `agent_hosts` SHALL have one account for agents, without a password and without
membership in any privileged group. It SHALL NOT be able to gain root rights, read another user's home or
the console's webhook URL. Its home SHALL be readable by itself only. [LOCAL] for the configuration, [HW]
for the behaviour (AC-SKY-AGENT-USER)

#### Scenario: Attempt to gain root rights
- **WHEN** a process of the agent user calls `sudo`
- **THEN** the call is refused

#### Scenario: Reading the console's data
- **WHEN** a process of the agent user reads the kiosk user's home or the file with the webhook URL
- **THEN** the read is refused

#### Scenario: Services without a login
- **WHEN** the machine has booted and nobody has logged in
- **THEN** the agent user's own services can run

### Requirement: No access to private networks
The agent user SHALL reach the Internet and the DNS servers the machine itself uses. Connections to
private, shared, link-local, multicast and reserved IPv4 addresses and to any IPv6 address outside the machine SHALL
be refused at once, and refusals SHALL be logged at a limited rate. This SHALL hold for containers that the
agent user starts. [LOCAL] for the rules, [HW] for the behaviour (AC-SKY-EGRESS)

#### Scenario: Internet
- **WHEN** a process of the agent user opens an HTTPS connection to a public host by its name
- **THEN** the connection succeeds

#### Scenario: Device at home
- **WHEN** a process of the agent user connects to the TV, the gaming PC, Home Assistant or the router's admin page
- **THEN** the connection is refused without waiting for a timeout, and the journal shows the refusal

#### Scenario: Neighbour over IPv6
- **WHEN** a process of the agent user connects to a device on the same network over its local IPv6 address
- **THEN** the connection is refused

#### Scenario: Other users
- **WHEN** the kiosk streams from the gaming PC, wakes the TV or sends an event to Home Assistant
- **THEN** the rules do not affect it

#### Scenario: Container on the machine's network
- **WHEN** the agent user starts a container that shares the machine's network, and a process in it connects to a device at home
- **THEN** the connection is refused

### Requirement: Exceptions for private services
Exceptions to the network rules SHALL come from the inventory, each with one address, one protocol and one
port. There SHALL be none by default. [LOCAL]

#### Scenario: Exception
- **WHEN** the inventory lists an exception for one address, protocol and port
- **THEN** the agent user reaches that port and no other port of that address

### Requirement: Servers of agents stay on the machine
A server started by the agent user SHALL be reachable from the machine itself, also through an SSH port
forward to the loopback address, and SHALL NOT be reachable from private networks, whatever address it
listens on. [HW]

#### Scenario: Development server on all addresses
- **WHEN** an agent starts a development server on all addresses, and a phone at home opens it
- **THEN** no connection is established

#### Scenario: Port forward
- **WHEN** the operator forwards a port over SSH to that server's loopback address
- **THEN** the page opens on the operator's laptop

### Requirement: No agent services without the network rules
The agent user's services SHALL NOT run while the network rules are not loaded. [LOCAL] for the
configuration, [HW] for the behaviour

#### Scenario: Rules fail to load at boot
- **WHEN** the network rules cannot be loaded during boot
- **THEN** the agent user's services do not start, and SSH for the administrator and the console work

#### Scenario: Rules are stopped
- **WHEN** an operator stops the unit that holds the rules
- **THEN** the agent user's services stop too

### Requirement: Memory and process limits
Everything the agent user runs SHALL share one memory limit, one swap limit and one limit on the number of
processes, all set in the inventory. When agents reach a limit, their own processes SHALL be slowed down or
stopped, and SSH for the administrator and the console SHALL keep working. [LOCAL] for the configuration,
[HW] for the behaviour

#### Scenario: Runaway process
- **WHEN** a process of the agent user allocates more memory than the limit
- **THEN** it is stopped, and a new SSH login of the administrator succeeds within 10 s

### Requirement: Removal is documented
The documentation SHALL describe how to take the capability off a machine. Taking a host out of
`agent_hosts` alone SHALL leave the network rules and limits in place. [LOCAL]

#### Scenario: Host taken out of the group
- **WHEN** a host is removed from `agent_hosts` and the playbook runs
- **THEN** nothing of the agent host is changed, and the account stays inside its rules
