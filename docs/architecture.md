# Skylab architecture

Skylab is the platform that provisions one Debian 13 machine. It is becoming an always-on hub for game
streaming, AI agents and remote development. **MoonlightOS** is its gaming subsystem: the console under
the TV.

Today the core, MoonlightOS and the account for agents exist. T3 Code runs on the machine; the agents
are installed and not signed in yet. Everything marked *planned* below is not built yet; the phase number (S2, S3, …) points to the [roadmap](roadmap.md). The decisions behind this document, with the rejected alternatives, are D1 to
D12 in the design of the OpenSpec change `evolve-moonlightos-into-skylab`.

| If you want to… | Read |
| --- | --- |
| know which part of the machine a role belongs to | [Subsystems](#subsystems) |
| change when the machine or the console sleeps | [Two lifecycles](#two-lifecycles) |
| decide whether work belongs here or in the homelab repository | [Ownership](#ownership) |
| change something that talks to the TV, the PC, Home Assistant or the network | [Integration contracts](#integration-contracts) |
| move the machine to another network | [Layer 2 dependencies](#layer-2-dependencies) |
| name or rename something | [Names](#names) |

## System context

Solid lines exist today, dotted lines are planned.

```mermaid
flowchart TB
  subgraph living["Living room"]
    pad["Controller"]
    tv["LG TV"]
    subgraph sky["Skylab (Debian 13)"]
      core["Core: SSH, journal, console"]
      game["MoonlightOS: gaming subsystem"]
      agents["Agent host: account, network rules, limits, tools, T3 Code"]
    end
  end
  subgraph lab["Owned by the homelab repository"]
    net["Network, firewall, DNS, WireGuard"]
    ha["Home Assistant"]
    mon["Prometheus, Loki, Grafana"]
    bak["Backup server"]
  end
  pc["Gaming PC (Sunshine)"]
  dev["Laptop"]
  cloud["Model providers, GitHub"]

  pad -->|USB receiver| game
  game -->|HDMI, Wake-on-LAN| tv
  game <-->|stream, Wake-on-LAN| pc
  game -->|power events| ha
  ha --> tv
  ha --> pc
  dev -->|SSH through WireGuard| net
  net --> core
  core -.->|S4: port forward| agents
  agents -.->|S4| cloud
  agents -.->|S6| bak
  core -.->|S7| mon
```

## Subsystems

| Subsystem | Roles | Purpose | State |
| --- | --- | --- | --- |
| Core | `base` | Debian check, SSH, security updates, journal, quiet console | in use |
| MoonlightOS | `hardware`, `boot`, `moonlight`, `kiosk`, `power` | everything the TV and the controller see, and when the machine sleeps | in use |
| Agent host | `agent_host` | unprivileged user, workspace, network rules, limits ([`agent-host.md`](agent-host.md)) | in use (S3) |
| Agent tools | in `agent_host` | rootless Podman, `aqua`, Node.js, pnpm, uv, GitHub CLI, Claude Code, Codex, OpenCode ([`agent-host.md`](agent-host.md#tools)) | in use (S3) |
| T3 Code | `t3code` | starts agents and shows them on the laptop ([`t3code.md`](t3code.md)) | running, agents not signed in yet (S4) |
| Operations | `backup`, `observability` | clients of the homelab's backup and monitoring | planned, S6 and S7 |

- The five MoonlightOS roles are one unit. They read each other's variables, share `/etc/moonlightos`
  and notify each other's handlers. `hardware` is one of them because it installs only what the
  picture, the sound and the controller need.
- A new subsystem gets its own roles and must not depend on MoonlightOS, so that a machine without a TV
  can use it. `base` knows neither of them: each role that needs a login adds its own account to the
  list of SSH users.
- **Inventory groups select capabilities.** `moonlight_clients` is the gaming capability, `agent_hosts`
  the account for agents. A machine that does both is in both groups. Leaving a group does not uninstall
  anything.
- Shared code is extracted when a second user exists. No role is split, renamed or created empty ahead
  of need.

## Two lifecycles

**Today there is one lifecycle.** The machine is a console: ending the session suspends it, and
switching on the controller wakes it. How that works is in the
[implementation plan](implementation-plan.md) and in the specs `power-control` and `kiosk-session`.

`power_always_on: true`, set in the inventory, is a stopgap until S2: the machine never suspends, but
nothing takes the place of the suspend. The kiosk keeps running and waking the PC, and no `sleep` event
is sent.

**Planned (S2):** a setting, `power_mode`, with `console` (today's behaviour, the default) and
`always_on`. In `always_on` mode the operating system runs until an explicit reboot or power-off, and
the gaming session comes and goes on top of it.

Operating system, planned:

```mermaid
stateDiagram-v2
  direction LR
  state "Operating system" as os {
    [*] --> Booting
    Booting --> Running
    Running --> Restarting: explicit reboot
    Restarting --> Booting
    Running --> Off: explicit power-off
  }
```

Gaming session, planned:

```mermaid
stateDiagram-v2
  [*] --> Idle: boot
  Idle --> Preparing: controller switched on
  Preparing --> Connecting: gaming PC answers
  Preparing --> Menu: menu combo
  Connecting --> Streaming: first frame
  Connecting --> Preparing: first error
  Connecting --> Menu: second error
  Streaming --> Menu: menu combo
  Streaming --> Ending: Home held, PC silent
  Preparing --> Ending: controller off for the grace period, Home held
  Menu --> Ending: controller off for the grace period, Home held
  Ending --> Idle: kiosk stopped, end event sent, display off
```

- **Idle** is the state the console does not have today: no kiosk, no boot logo, display output off, no
  probe of the PC and no Wake-on-LAN.
- **Preparing** wakes the TV, sends the `wake` event once and shows the loading screen.
- **Streaming** goes on when the controller is switched off, as today.
- **Maintenance mode** refuses to start a session.

In `console` mode `Ending` leads to suspend and a resume leads to `Preparing`. The modes differ
nowhere else. Switching off today's `power_*_sleep_enabled` settings does **not** give an always-on
machine: without an idle state the console keeps waking the PC.

## Ownership

Two repositories, two owners of state. Skylab must be installable from this repository and a private
inventory alone: no checkout of the homelab repository, no access to its state, no credentials for its
infrastructure.

| Area | Skylab (this repository) | Homelab repository |
| --- | --- | --- |
| The machine | packages, users, services, console, power, SSH server | nothing |
| Network | an interface with DHCP, as Debian installed it | networks, switch ports, firewall, address reservation, DNS |
| Remote access | accepts SSH | WireGuard, routes and the firewall rule that lets a device in |
| TV and gaming PC | wakes both, streams from the PC, reports power events | Home Assistant's automation: TV input and power, PC sleep and wake |
| Agents, T3 Code *(planned)* | everything on the machine, also what agents may reach from it | nothing for the laptop |
| Backups *(planned)* | what is saved, when, and the restore test | the server, storage, access for this machine |
| Monitoring *(planned)* | exporter, log agent, what may leave the machine | storage, dashboards, alerts |

Skylab runs no VPN, tags no VLANs and publishes nothing to the Internet. Changing that needs its own
decision in an OpenSpec change.

## Integration contracts

Rules for every contract:

- Names, addresses, MAC addresses, URLs and credentials are inventory variables. Real values are only in
  the git-ignored `ansible/inventory/hosts.yml` and `host_vars/`. An optional integration is off while
  its variable is empty.
- The machine keeps working when the other side is down: gaming, SSH and local services never wait for
  a homelab service.
- A contract changes by addition. New fields may appear, readers ignore the ones they do not know, and
  the old form works until the other side has moved.

### Power events to Home Assistant

| | |
| --- | --- |
| Skylab owns | sending: role `power`, helper `power-notify` |
| Homelab owns | the webhook, its ID and the automation behind it |
| Direction and format | Skylab → Home Assistant, HTTPS `POST` with `{"event": "wake"}` or `{"event": "sleep"}` |
| Inputs | `power_events_url` (secret: it contains the webhook ID), `power_events_on_wake`, `power_events_on_sleep`, `power_events_retry_sec` |
| When Home Assistant is down | `wake` is retried for `power_events_retry_sec`, `sleep` gets one attempt; the failure is in the journal, and the session and the suspend go on |

The full contract, with TLS, timing and an example automation, is in
[`home-assistant.md`](home-assistant.md). `wake` and `sleep` describe the console as the home sees it,
so `always_on` mode *(planned, S2)* keeps both values and sends them for the gaming session.

### Waking the TV

| | |
| --- | --- |
| Skylab owns | the magic packet, sent before the `wake` event: role `power`, helper `power-notify` |
| Homelab owns | the network both are on, and the TV's input and power-off through Home Assistant |
| Direction and format | Skylab → TV, Wake-on-LAN magic packet to the local broadcast address, UDP port 9 |
| Inputs | `power_events_tv_mac` |
| When the TV does not react | nothing waits for it: the stream starts, and someone switches the TV on with its remote |

This packet does not leave the machine's network; see [Layer 2 dependencies](#layer-2-dependencies).

### Gaming PC

| | |
| --- | --- |
| Skylab owns | waking the PC, the stream, noticing that the PC went to sleep: roles `kiosk` and `power` |
| Homelab owns | firewall rules between the networks, the PC's address and DNS name, a permanent ARP entry on the gateway so that a packet reaches the sleeping PC |
| Direction and format | Skylab → PC: magic packet to the PC's **address** (UDP 9 and 47998), Moonlight over TCP 47984, 47989, 48010 and UDP 47998 to 48000 |
| Inputs | `kiosk_start_host`, `kiosk_start_host_mac`, `kiosk_start_app`, `kiosk_sunshine_host` |
| When the PC does not answer | the loading screen says so after `kiosk_start_host_wait_sec` and keeps waiting; the menu opens on request |

Sunshine on the PC is set up by hand ([`dual-boot-host.md`](dual-boot-host.md)); neither repository
manages it.

### Remote access

| | |
| --- | --- |
| Skylab owns | the SSH server and who may log in, with keys only: roles `base` and `agent_host` |
| Homelab owns | the VPN, the route and the firewall rule for each device |
| Direction and format | device → Skylab, SSH on TCP 22 |
| Inputs | `ansible_host`, `ansible_user`, `base_ssh_allowed_users`, `base_ssh_disable_password_auth`, `agent_host_authorized_keys` |
| When the VPN is down | no access from outside; SSH inside the house works as far as the firewall allows, and the console is unaffected |

[T3 Code](t3code.md) listens on loopback and is reached through an SSH port forward, so it needs no other rule.

### Address and name

| | |
| --- | --- |
| Skylab owns | nothing: Ansible does not touch the network configuration |
| Homelab owns | the DHCP reservation, the private DNS names of this machine and of the PC |
| Direction and format | homelab → Skylab, DHCP and DNS |
| Inputs | `ansible_host`, and names or addresses in `kiosk_start_host`, `kiosk_sunshine_host` and `power_events_url` |
| When DHCP or DNS is down | a PC given by address still streams while the lease is valid; one given by name does not, and events fail and are logged |

### Backup *(planned, S6)*

| | |
| --- | --- |
| Skylab owns | the client: what is saved and when, encryption, the restore test |
| Homelab owns | the backup server, a repository and credentials for this machine, firewall access, pruning |
| Direction and format | Skylab → backup server, encrypted restic snapshots |
| Inputs | repository URL and credentials, in the private inventory |
| When the server is down | the run fails, is logged and is tried again at the next schedule; nothing else depends on it |

### Monitoring *(planned, S7)*

| | |
| --- | --- |
| Skylab owns | the exporter, the log agent and an allow-list of what may leave the machine |
| Homelab owns | the way in, storage, dashboards and alerts |
| Direction and format | metrics and selected journal entries to the homelab; whether it scrapes or receives is decided in S7 |
| Inputs | endpoint and credentials, in the private inventory |
| When monitoring is down | a limited local buffer, then data is lost; gaming and agents are unaffected |

## Layer 2 dependencies

What works only while the other device is on the machine's own network:

| Function | Why | Without a shared network |
| --- | --- | --- |
| Waking the TV (`power_events_tv_mac`) | the magic packet is a broadcast, and a router does not forward it | **required today.** S8 *(planned)* adds a configurable destination, so the packet can go to the TV's address through the gateway. Until then: leave the variable empty and let another device on the TV's network wake it |
| Moonlight finding PCs by itself | discovery uses mDNS | optional: `sudo moonlightos-pair <address>` pairs without discovery |

Streaming, waking the PC and the events to Home Assistant use addresses or names and already work
across networks. A new function that reaches the TV, the PC or Home Assistant has to do the same, or it
is added to this table with a setting for a routed alternative.

## Names

| Class | Examples | Rule |
| --- | --- | --- |
| Platform identity | repository name and description, start of `README.md`, `AGENTS.md`, `openspec/config.yaml`, platform docs, new roles | **Skylab** |
| Gaming identity | logo and Plymouth theme, `moonlightos-*` and `moonlight-kiosk` commands and units, `/etc/moonlightos`, `MOONLIGHTOS_*`, package revision `1moonlightos<N>`, kiosk user, gaming docs and specs | stays **MoonlightOS** (or Moonlight) |
| Compatibility | inventory group `moonlight_clients`, webhook URL and events, the webhook's `User-Agent`, HDMI input name on the TV, journal identifiers | stays: other systems or the private inventory depend on it |
| Separate migration | host name, DNS name, address reservation, local checkout directory, files that `base` installs under a `moonlightos` name | each one is its own decision, independent of the others |

- New platform-wide commands and units use the prefix `skylab-`.
- The files `base` installs (`10-moonlightos.conf` for sshd, `90-moonlightos.conf` for journald) belong
  to the platform but keep their names: a rename needs a task that removes the old file and gives the
  operator nothing.
- Renaming anything in the second or third row needs its own change with a migration.
- A change that only touches names or documents leaves `ansible/`, `packaging/` and `scripts/` alone
  (AC-REPO-4).
