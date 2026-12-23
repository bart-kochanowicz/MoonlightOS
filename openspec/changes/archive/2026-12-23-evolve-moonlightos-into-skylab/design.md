# Design

This document fixes the target architecture and the decisions that later phases build on. The phases
themselves are in `docs/roadmap.md`. Motivation and scope: [`proposal.md`](proposal.md).

## Context

### What exists

One playbook applies six roles, in order, to one inventory group (`moonlight_clients`): `base`,
`hardware`, `boot`, `moonlight`, `kiosk`, `power`. Idempotency, offline template tests and the review
gates work well and stay. Four facts shape the design:

1. **Suspend is the session lifecycle.** The machine has no notion of "nobody is playing" other than
   being asleep. See the table below.
2. **The roles are one subsystem already.** `moonlight`, `kiosk`, `boot` and `power` read each other's
   variables, share `/etc/moonlightos` and notify each other's handlers. `hardware` installs only what
   the TV, sound and controller need. That leaves `base` to share, and it depends on the kiosk in one
   line (`DenyUsers` for the kiosk user).
3. **Intel specifics are few and known:** the package list and the firmware check in `hardware`;
   `kiosk_drm_device` and `kiosk_libva_driver`; the ALSA card name `PCH`; and the render node,
   `modetest -M i915` and `i915_display_info` in `moonlightos-diag`.
4. **The machine froze hard during a stream on 2026-12-08**, with no picture, controller, network or
   SSH. The cause is not known, and the `trial-drm-renderer` change is still collecting evidence. On a
   console that is a nuisance; on an always-on server it ends every agent's work.

### Assumptions that depend on suspend and resume

| Where | Today | Why it breaks when the machine never sleeps |
| --- | --- | --- |
| `pad-sleep`, `host-sleep` | end with `systemctl suspend`, the only two places that suspend | nothing would end the session |
| `kiosk-console` | has the states loading, stream and menu, but **no idle** | loading sends Wake-on-LAN to the PC every 5 s without a limit, so a PC that was put to sleep is woken again |
| `moonlightos-console-sleep`, `-resume` | the sleep targets end and start a session | those targets are never reached |
| udev rules | "pad gone" starts the countdown; "pad on" starts only the Home-button watcher | nothing starts a session, because until now the USB wake did |
| `moonlightos-power-events*` | `wake` and the TV packet after every resume **and every boot**; `sleep` before suspend and power-off | a maintenance reboot at night would switch on the TV and the PC, and the end of a session would send nothing |
| SSH guard in both helpers | an open SSH session blocks the suspend, and a Home hold then does not even end the stream | with remote development someone is logged in most of the time, so Home would stop working |
| Power sounds | wanted by the sleep targets | silent sessions; a beep at every maintenance reboot |
| logind | no setting, so Debian's default applies: a short press of the power button powers off | one press ends all agents |

**Consequence:** switching off the three existing flags (`power_pad_sleep_enabled`,
`power_guide_sleep_enabled`, `power_host_sleep_enabled`) does not give an always-on machine. It gives a
console that never lets the TV and the PC sleep. The gaming session needs a lifecycle of its own.

### What the homelab already provides

Checked read-only in the homelab repository on 2026-12-23:

- SSH to the client from the Admin network, and since that day (homelab PR #287) from **one** WireGuard
  peer, the laptop, on TCP 22 only. The route is added by hand on that device. Phones and tablets have
  no access.
- The Home Assistant automation reads only `event` from the webhook body, ignores other fields, and
  runs in `restart` mode, so a newer event cancels an older one still running.
- The gateway can keep a permanent ARP entry for a sleeping host, so a **routed unicast** magic packet
  reaches it. The gaming PC is woken that way today.
- The backup server accepts connections only from the cluster's nodes. The monitoring namespace denies
  ingress by default. Neither is reachable from the client yet.
- The network number planned for the development network is free, and the network does not exist yet.

## Goals / Non-Goals

**Goals:**

- One architecture that all later phases can cite, small enough to keep in mind.
- Boundaries that let a phase be built, shipped and rolled back alone.
- The gaming experience stays as it is at every step.

**Non-Goals:**

- Designing each phase in detail. A phase's change does that, with the code as it is by then.
- Numbers for resource limits. They need measurements first (S5).
- A general platform for many machines. There is one machine and, some day, its replacement.

## Target architecture

### System context

```mermaid
flowchart LR
  subgraph living["Living room"]
    pad["Controller"]
    tv["LG TV"]
    subgraph sky["Skylab (Debian 13)"]
      core["Core: SSH, power, security"]
      game["MoonlightOS: gaming subsystem"]
      agents["Agent host: T3 Code, coding agents, toolchain"]
    end
  end
  subgraph lab["Owned by the homelab repository"]
    net["Network, firewall, DNS, WireGuard"]
    ha["Home Assistant"]
    mon["Prometheus, Loki, Grafana"]
    bak["Backup server"]
  end
  pc["Gaming PC (Sunshine)"]
  dev["Laptop, later phone"]
  cloud["Model providers, GitHub"]

  pad -->|USB receiver| game
  game -->|HDMI| tv
  game <-->|stream, Wake-on-LAN| pc
  game -->|session events| ha
  ha --> tv
  ha --> pc
  dev -->|SSH through WireGuard| net
  net --> core
  core -->|port forward| agents
  agents --> cloud
  agents -.->|S6| bak
  core -.->|S7| mon
```

### Subsystems and the roles behind them

| Subsystem | Roles | Purpose |
| --- | --- | --- |
| Core | `base` | SSH, journal, console, watchdog, security updates |
| MoonlightOS | `hardware`, `boot`, `moonlight`, `kiosk`, `power` | everything the TV and the controller see, and when the console may sleep |
| Agent host (S3, S4) | new: `agent_host`, `t3code` | unprivileged user, workspace, toolchain, T3 Code |
| Operations (S6, S7) | new: `backup`, `observability` | clients of homelab services |

### Repository structure

Existing paths stay. A directory appears in the phase that first puts something in it:

```text
skylab/
├── ansible/
│   ├── site.yml                      one entry point; one play per capability group (S3)
│   ├── inventory/
│   │   ├── hosts.example.yml
│   │   └── group_vars/
│   │       ├── all.yml               whole-machine settings (S3)
│   │       ├── moonlight_clients.yml gaming capability (existing name, kept)
│   │       └── agent_hosts.yml       agent capability (S3)
│   └── roles/
│       ├── base/ hardware/ boot/ moonlight/ kiosk/ power/     existing
│       ├── agent_host/               S3
│       ├── t3code/                   S4
│       ├── backup/                   S6
│       └── observability/            S7
├── docs/
│   ├── architecture.md               S1
│   ├── roadmap.md                    S1
│   └── …                             existing gaming docs stay where they are
├── openspec/  packaging/  scripts/  .github/
└── AGENTS.md  CLAUDE.md  README.md
```

### Two lifecycles

The operating system runs from boot to an explicit reboot or power-off. The gaming session comes and
goes on top of it.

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

- **Idle** means: kiosk stopped, Plymouth quit, display output off, no probe of the PC, no
  Wake-on-LAN. The machine waits for a udev event and does nothing else for the gaming side.
- **Preparing** sends the TV's magic packet and the `wake` event once, and shows the loading screen.
- **Streaming** with the controller off keeps going, as today. Only a Home hold or a silent PC ends it.
- **Maintenance mode** refuses session requests. Boot, reboot and power-off do not start a session.

In console mode, `Ending` leads to suspend and a resume leads to `Preparing`, which is today's
behaviour. The two modes differ in what comes after `Ending` and before `Preparing`, and nowhere else.

## Decisions

### D1. One repository, one site playbook, groups select capabilities

A host gets a capability by being in an inventory group. `site.yml` gets one play for the roles every
host needs (`base`), run on the union of the groups, then one play per group: `moonlight_clients`
(gaming) and `agent_hosts` (agents). Tags still select a single role. The existing private inventory
keeps working as it is: `moonlight_clients` keeps its name, and there is no new parent group that a host
would have to join.

| Profile | Groups |
| --- | --- |
| Gaming-only machine | `moonlight_clients` |
| Agent server or development workstation | `agent_hosts` |
| Full Skylab | both |

- Rejected: `skylab_*_enabled` flags for each capability. Ansible already has a construct for "this
  host is one of those", with variables scoped to it. Flags would add a condition to every role and a
  second way to say the same thing. Flags *inside* a role (`power_pad_sleep_enabled`) stay: they switch
  a behaviour, and the role removes what it installed.
- Rejected: separate playbooks per capability. They duplicate the shared roles or leave their order to
  the operator. `--tags` does the same job.
- Rejected: separate "agent" and "development" profiles. Agents need the same toolchain a person does,
  and there is no machine that would have only one of them.

**Leaving a group does not uninstall.** Ansible stops managing the capability, and its services keep
running until they are disabled by hand. A clean removal is a reinstall, which S6 makes routine.
Writing and testing uninstall paths for every role is not worth it for one machine.

### D2. Shared code is extracted when a second user exists

No role is renamed (`base` to `common`), split or moved ahead of need, and no empty role is added. The
kiosk line in `base` moves out in S3, when a host without a kiosk becomes possible. Intel variables move
into hardware profiles in S9, when an AMD machine exists to test against.

- Rejected: a modular refactoring phase right after S1. It would touch every role of a working console
  without a visible benefit, and its abstractions would be guesses. The capability split is small and
  comes in S3 with its first user, with `changed=0` on the running machine as the proof.

### D3. Always-on is a mode of the power role, with one seam

`power_mode: console | always_on`, default `console`, so the dedicated console stays a supported
profile. Both suspend call sites and the resume path go through one "session start / session end"
seam. In `console` mode the seam suspends; in `always_on` it returns to idle.

The likely form is a systemd target for the gaming session that the console, the events and the sounds
attach to, the way they attach to the sleep targets today. S2 confirms or replaces that.

`always_on` also needs, besides the session work:

- suspend refused by systemd (`AllowSuspend=no` in a `sleep.conf` drop-in), so that nothing suspends the
  machine by accident. This is the safety net, not the mechanism: on its own it only makes the helpers
  fail;
- an explicit power button policy;
- the hardware watchdog (`RuntimeWatchdogSec=`, in `base`), so that a hard freeze ends in a reboot instead of an
  outage until someone comes home;
- the firmware option to switch on after a power failure [HW].

- Rejected: masking the sleep targets only. See the consequence above: there would be no idle state.
- Rejected: an inhibitor lock held by T3 Code or an SSH session. The machine would sleep when no agent
  runs, and then it cannot be reached: only someone in the room can wake it.

### D4. Keep the webhook contract: same URL, same event values

`wake` and `sleep` already describe the console as the home sees it, not the operating system: "someone
wants to play" and "nobody plays any more". In `always_on` mode the session sends them. Home Assistant
needs no change, so the two repositories do not have to be deployed together.

| Aspect | Contract |
| --- | --- |
| Events | `wake` at session start, `sleep` at session end. In console mode also at boot and power-off, as today |
| Payload | `{"event": "wake"}` or `{"event": "sleep"}`. New fields may be added; readers ignore unknown ones |
| Authentication | the secret webhook ID in the URL, over verified HTTPS, from private addresses only |
| Delivery | `wake` is retried for `power_events_retry_sec`. `sleep` gets one attempt before a suspend; in `always_on` nothing waits for it, so it is retried for a short, limited time |
| Ordering | a new event cancels the retries of the previous one, so a late `sleep` never follows a newer `wake` |
| Idempotency | one event per session transition; receiving the same event twice changes nothing |
| Failure | logged, never blocks the session or the machine |

- Rejected: new names (`session_started`, `session_ended`) now. They say it better, but both sides would
  have to change together for no new behaviour. If Home Assistant ever needs to tell a session from a
  power transition, an added field does it.
- Rejected: MQTT. It gives retained state, but adds a client, credentials and a firewall rule.

### D5. The TV's magic packet gets a configurable destination

Today it is a broadcast on the client's network. The destination becomes a setting whose default is the
broadcast. After the network move it can be the TV's address: the gateway's permanent ARP entry, used
for the gaming PC already, may make a separate relay unnecessary [HW]. If the TV ignores routed packets,
the fallback is a relay or Home Assistant sending the packet, and the client's packet is switched off by
leaving the MAC empty.

### D6. One unprivileged agent user, separate from the kiosk and the administrator

Agents, T3 Code and the toolchain run as one dedicated user without sudo, with a private home. Resource
control and egress rules can then be attached to one user.

- Containers: rootless only. The system Docker socket is equal to root, so it is never given to this
  user.
- Credentials: a GitHub identity limited to the repositories the agents work on, able to push branches
  and open pull requests, while the rulesets keep merging a human decision. No Terraform state,
  Kubernetes, Talos or UniFi credentials. Installing `kubectl` or `terraform` grants nothing by itself.
- SSH: keys only, before the agent user exists. Password logins are still allowed today.
- **Network egress.** Until the network move, agents share a network with the TV and family devices, and
  a switch does not filter inside one network. A host firewall rule for the agent user (Internet and DNS
  allowed, private ranges refused, exceptions from the inventory) closes that gap in S3.

- Rejected: a virtual machine or one user per agent. 8 GB of memory does not leave room for a VM, and
  T3 Code expects its agents, worktrees and credentials in one home.
- Accepted limit: agents in the same account can read each other's files and tokens.

### D7. T3 Code through its own service, on loopback

T3 Code v0.1.17 documents a background service for Linux: a systemd **user** service that needs
lingering, starts at boot, survives logout, binds to localhost by default and reads
`~/.t3/service.env`. Its launcher installs exact versions, tests a new one before it commits, and
restores the database if the update fails. Skylab uses that service and does not write its own unit.

Sources, at the commit of the tag `v0.1.17` (`7d83e0c`):
[background service](https://github.com/pingdotgg/t3code/blob/7d83e0cad934e53da313b1e4e410695d9706669d/docs/user/background-service.md),
[updating](https://github.com/pingdotgg/t3code/blob/7d83e0cad934e53da313b1e4e410695d9706669d/docs/user/updating.md) and
[server updates](https://github.com/pingdotgg/t3code/blob/7d83e0cad934e53da313b1e4e410695d9706669d/docs/internals/07_server-updates.md).
S4 checks them again for the release it installs.

- Ansible creates the user, enables lingering, installs one pinned release with a verified checksum,
  runs the service installation once and sets the environment. T3 Code's own updater does later updates,
  because it owns the database rollback. Ansible must not downgrade a newer version.
- Access in the first network phase is an SSH port forward, so it needs nothing new from the homelab.
- T3 Connect is a relay outside the house and falls under the "no other networking dependency" rule.
  It stays off unless the owner decides otherwise.
- `t3 service protect` writes its own systemd drop-ins with sudo. Ansible owns those settings (S3, S5),
  so it is not run.
- Threads: upstream says that supported threads continue after a restart. This is a convenience to
  check [HW], not a guarantee to build on.

- Rejected: a system unit with `User=`. It would bypass the launcher, and with it updates and rollback.

### D8. Resource control on the user slices

The kiosk opens a logind session, so Moonlight runs in the session scope of the kiosk user, **not** in
`moonlight-kiosk.service`. Limits set on that service would not apply to it. The agent user's processes
are in that user's slice, including T3 Code and rootless containers. Both slices are children of
`user.slice`, which is where the kernel compares their weights.

- S3 sets a protective baseline: SSH and the journal keep working when the agent slice exhausts memory.
- S5 measures and tunes weights, and applies a gaming profile at session start through the seam of D3.
- Prefer weights and `MemoryHigh` (slow down) to quotas and `MemoryMax` (stop and kill).

### D9. Hardware differences are variables, in the host's inventory

PCI path, VA-API driver, ALSA names, output mode and the package list are variables already. S9 adds the
firmware check and the diagnostics' render node and Intel commands. A profile file per machine type is written when the
second type exists. AMD graphics, HDR and 4K at 120 Hz stay [HW] unknowns until measured.

### D10. Names

| Class | Examples | Rule |
| --- | --- | --- |
| Platform identity | repository name and description, `README.md` introduction, `AGENTS.md`, `openspec/config.yaml`, new docs, new roles | Skylab |
| Gaming identity | logo, Plymouth theme, `moonlightos-*` and `moonlight-kiosk` units and commands, `/etc/moonlightos`, `MOONLIGHTOS_*`, package revision `1moonlightos<N>`, kiosk user, gaming docs and specs | stays MoonlightOS |
| Compatibility | inventory group `moonlight_clients`, webhook URL and events, `User-Agent` of the webhook, HDMI input name on the TV, journal identifiers | stays; other systems or the private inventory depend on it |
| Separate migration | hostname, DNS name, DHCP reservation, firewall rule names (homelab), local checkout directory, files that `base` installs under a `moonlightos` name | own change or own decision |

The files from `base` (`10-moonlightos.conf` for sshd, `90-moonlightos.conf` for journald) belong to the
platform by role but keep their names. Renaming a deployed file needs a removal task for the old one and
gives the operator nothing.

New platform-wide units and commands use the prefix `skylab-`.

### D11. Specs describe the present, the roadmap the future

A delta spec is merged into `openspec/specs/` when its change is archived. Always-on requirements written
now would claim behaviour that does not exist. This change therefore adds only requirements that hold
once it is merged; everything planned is in the roadmap.

### D12. Phase order

The requested order is changed in three places:

| Requested | Here | Reason |
| --- | --- | --- |
| Modular provisioning second | dissolved into S3 (capability groups) and S9 (hardware profiles) | D2 |
| Always-on third | S2 | T3 Code on a machine that sleeps, and that only someone in the room can wake, is not usable remotely |
| Backups with observability | S6 backups, then S7 observability | unpushed work on a single SSD is at risk from the first day agents run; dashboards are not |

## Risks / Trade-offs

- **One failure domain.** The GPU driver, the console and the agents share a kernel; the freeze of
  2026-12-08 showed what that means. → The watchdog in S2, backups in S6, and pushing branches early.
  Two machines would remove the risk and are the fallback if freezes go on.
- **8 GB of memory for a stream, agents, builds and a headless browser.** → A baseline limit in S3 and
  measurements in S5. More memory for the current machine may be cheaper than any tuning; check the
  supported modules before S4.
- **S2 rewrites the part of the console that works best.** → The mode defaults to `console`; the site
  setting switches it, and switching back is one playbook run. Both modes are covered by offline tests.
- **Agents run untrusted code on the family's network until S8.** → Egress rules in S3 (D6).
- **The roadmap gets out of date.** → It holds scope and dependencies, not designs. Every phase's change
  updates it.
- **Two names confuse readers.** → The table in D10, a line in `AGENTS.md`, and the README introducing
  both in its first section.
- **T3 Code is young and changes fast** (v0.1.17). → Pin the first install, use upstream's updater with
  rollback, and keep unpushed work in Git rather than only in its database.

## Migration Plan

1. Merge this change's [LOCAL] work: documents only. Rollback: revert the merge.
2. Run the playbook once and confirm `changed=0` (AC-REPO-4).
3. The owner renames the GitHub repository. The steps, checks and rollback are task group 4 in
   [`tasks.md`](tasks.md).
4. Archive this change, then propose S2.

The rename has few dependencies. GitHub keeps issues, pull requests, rulesets and Actions with the
repository and redirects the old web and Git URLs. The redirect lasts as long as **no new repository
takes the old name**, so `MoonlightOS` must not be reused. The homelab repository does not link to this
one.

## Open Questions

These affect later phases only. The recommendation is what the roadmap assumes.

| Question | Needed for | Recommendation |
| --- | --- | --- |
| What does a short press of the power button do in `always_on` mode? | S2 | Nothing; a long press forces power-off in firmware |
| How is a session started again while the controller is still on after the PC went to sleep? | S2 | A short press of Home in idle starts a session |
| Is access from a phone needed before the network move? | S4 | No. It needs a homelab rule for that device and a listener beyond loopback |
| Docker or Podman, and which tool pins the toolchain? | S3 | Decide in S3 against the repositories the agents will work on |
| Automatic security updates and reboots? | S3 | Security updates yes, reboots only announced |
