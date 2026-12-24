# Skylab roadmap

How the MoonlightOS console grows into Skylab, an always-on hub for game streaming, AI agents and
remote development. **Everything from S2 on is planned, not built**, with two exceptions:
`power_always_on` already keeps the machine from sleeping (a stopgap that S2 replaces), and the first
change of S3 is on the machine since 2026-12-24. What exists
today and how the parts fit together: [`architecture.md`](architecture.md). References D1 to D12 are
decisions in the design of the OpenSpec change `evolve-moonlightos-into-skylab`.

Phases are numbered S1 to S9, so they are not confused with phases 0 to 3 of
[`implementation-plan.md`](implementation-plan.md), which remain the plan and record of the gaming
subsystem. Each phase is one OpenSpec change (S3 has two), proposed when it is ready to build. A
phase that waits for hardware or for the homelab has no open change. A phase's change also updates this
file: it holds scope, order and dependencies, not designs.

Criteria named `AC-SKY-*` are proposals. The phase's change confirms them and adds them to
[`implementation-plan.md`](implementation-plan.md). Numbers marked *(measure)* are set after a baseline
measurement.

```mermaid
flowchart LR
  S1["S1 Identity and architecture"] --> S2["S2 Always-on mode"]
  S1 --> S3["S3 Agent host foundation"]
  S2 --> S4["S4 T3 Code and agents"]
  S3 --> S4
  S4 --> S5["S5 Resource management"]
  S4 --> S6["S6 Backup and recovery"]
  S3 --> S7["S7 Observability"]
  S2 --> S8["S8 Network move"]
  S6 --> S9["S9 Hardware move"]
  sw(["managed switch, homelab network"]) -.-> S8
  hw(["replacement machine"]) -.-> S9
```

**Remote AI development is usable after S4**, over SSH from the laptop, without waiting for S5 to S9.
The desk work of S2 and S3 can overlap, on separate branches.

Every phase that changes roles also has these criteria: `scripts/validate.sh` passes [LOCAL]; the second
playbook run reports `changed=0` [HW] (AC-ANSIBLE-IDEMPOTENT); a session from the controller works as
before [HW] (AC-KIOSK-CONSOLE-WAKE or its always-on counterpart).

## S1: Identity and architecture

| | |
| --- | --- |
| Objective | Skylab is the platform, MoonlightOS its gaming subsystem; boundaries and order are agreed |
| Motivation | Later changes need a shared vocabulary and decisions to cite |
| Scope | OpenSpec change `evolve-moonlightos-into-skylab`: documents, agent context, repository rename checklist |
| Non-goals | Anything the playbook deploys |
| Dependencies | None |
| Homelab | None. Its texts that mention the client stay correct |
| Risks | Two names confuse readers: naming table, one line in `AGENTS.md` |
| Acceptance | AC-REPO-1; AC-REPO-4: no difference under `ansible/`, `packaging/`, `scripts/` |
| Local validation | `scripts/validate.sh`, `git diff` against `main` for those directories |
| Hardware validation | One playbook run after the merge reports `changed=0` |
| Rollback | Revert the merge; rename the repository back |

## S2: Always-on mode with a gaming session lifecycle

| | |
| --- | --- |
| Objective | The machine stays up around the clock while the console still feels like a console |
| Motivation | Remote work needs a machine that is reachable without someone switching on a controller |
| Scope | `power_mode` (default `console`), which replaces the stopgap `power_always_on`; idle state in the console supervisor; session start on "controller on"; session end from pad sleep, Home hold and a silent PC; `wake` and `sleep` events, the TV packet and sounds bound to the session; suspend refused; power button policy; hardware watchdog; a limit on how long the loading screen waits (it wakes the PC without end today, and a still logo is bad for an OLED) |
| Non-goals | Any agent software; new event names; detecting that the TV was switched off, apart from measuring whether the machine can see it |
| Dependencies | S1. `trial-drm-renderer` decided and `start-kiosk-without-network` archived, because S2 edits the same spec and a machine that freezes should not be called always-on |
| Homelab | None required: same webhook, same events. Later: wording in its runbook |
| Risks | Regression in the console: the mode is off by default, both modes tested offline. The PC is woken again after its sleep: covered by AC-SKY-IDLE. The watchdog reboots a healthy machine: long timeout, watched for two weeks |
| Local validation | Render tests for both modes; helper tests with stubs for every transition, including "idle sends no packet" and "a boot sends no event" |
| Rollback | `power_mode: console`, one playbook run |

Acceptance [HW], with `power_mode: always_on`:

| ID | Criterion |
| --- | --- |
| AC-SKY-UPTIME | Over 7 days of normal use the machine never suspends and has no unplanned reboot; `systemctl suspend` is refused |
| AC-SKY-SESSION-START | Controller on in idle → loading screen, TV and PC on, input selected, stream running; no slower than the wake from suspend measured before the change |
| AC-SKY-SESSION-END | Home hold, controller off for the grace period, and "Sleep" on the PC each end the session: one `sleep` event, TV and PC follow the existing options, and an SSH session opened before stays connected |
| AC-SKY-IDLE | One hour in idle: no Wake-on-LAN packet, no probe of the PC, no `wake` event, the PC and the TV stay off, Moonlight and Plymouth do not run |
| AC-SKY-BOOT-QUIET | A reboot with nobody playing switches on neither the TV nor the PC |
| AC-SKY-SSH-GUARD | With an SSH session open, a Home hold still ends the gaming session |
| AC-SKY-WATCHDOG | A forced kernel hang ends in a reboot and SSH is back without anyone at the machine |
| AC-SKY-POWER-LOSS | After the power is cut and restored the machine boots by itself |
| AC-SKY-CONSOLE-MODE | With `power_mode: console` the AC-POWER-* and AC-KIOSK-CONSOLE-* checks still pass |

## S3: Agent host foundation

| | |
| --- | --- |
| Objective | A safe, reproducible place for agents to work |
| Changes | 1. `add-agent-host`: groups, account, network rules, limits, SSH, security updates; see [`agent-host.md`](agent-host.md) for how it works. 2. `add-agent-toolchain`: Git, rootless Podman, and `aqua` with a small set of pinned tools. Both are on the machine; their open checks are in their `tasks.md` |
| Motivation | Agents run generated and third-party code. The boundary has to exist before the tools |
| Scope | Inventory group `agent_hosts` and one play per group (D1), as a first step that changes nothing on the client; agent user without sudo, lingering, private home; workspace layout; SSH keys only and an explicit list of users; egress rule for the agent user; baseline slice settings; Git, GitHub CLI, rootless containers; pinned toolchain (Node.js, pnpm, uv; everything else, such as Terraform, kubectl, Helm and Ansible, comes from the pins of the repository that uses it); security updates |
| Non-goals | T3 Code and the agents' CLIs; tuning; infrastructure credentials; local models; Playwright's system packages until a repository uses it |
| Dependencies | S1. Independent of S2 |
| Homelab | None |
| Risks | Lock-out when password logins go off: the key is checked first, and a timer on the machine takes an SSH change back unless a new login works. The egress rule blocks something needed: exceptions in the inventory, refusals logged |
| Local validation | Render tests with and without each group; checks that versions are pinned, that the agent user is in no privileged group, and that the example inventory parses |
| Rollback | The removal steps in [`agent-host.md`](agent-host.md#removing-it); leaving the group alone changes nothing. The gaming play is untouched |

Workspace in the agent user's home:

| Directory | Content | Class |
| --- | --- | --- |
| `~/src/<repository>` | clones | reproducible, except unpushed branches: backed up |
| T3 Code's worktree directory | one worktree per task | reproducible, except uncommitted work: backed up |
| `~/.t3/userdata`, agents' own settings | application state | persistent: backed up |
| `~/.cache`, package stores, container images, browsers | caches | disposable: excluded, with a size limit |
| `~/.config/gh`, SSH keys, agents' logins | credentials | not backed up: issued again after a recovery |

| ID | Criterion |
| --- | --- |
| AC-SKY-GROUPS | Introducing the groups alone reports `changed=0` on the running client [HW] |
| AC-SKY-PROFILE | A gaming-only and an agents-only inventory each apply only their own roles [LOCAL], and an agents-only run works on a clean Debian 13 virtual machine |
| AC-SKY-AGENT-USER | The agent user cannot use sudo, read the kiosk user's home or the webhook URL, or reach a system container socket [HW] |
| AC-SKY-EGRESS | As the agent user, also from a container: GitHub and a package registry answer; the TV, the gaming PC and Home Assistant do not [HW] |
| AC-SKY-TOOLCHAIN | As the agent user, the checks of this repository and of the homelab repository run from fresh clones, without `sudo` or credentials [HW] |
| AC-SKY-SSH-KEYS | Password logins are refused; the administrator and the agent user log in with keys; the kiosk user and root do not [HW] |

## S4: T3 Code and AI agents

| | |
| --- | --- |
| Objective | Start, follow and finish agent work on Skylab from the laptop |
| Motivation | The main reason for the platform |
| Scope | T3 Code through its own background service (D7); Claude Code, Codex and OpenCode at pinned versions; interactive sign-in documented step by step; access through an SSH port forward; update, recovery and removal steps; the flow from worktree to pull request with a human merge |
| Non-goals | Access from phones; T3 Connect; public or private HTTPS; agents that deploy |
| Dependencies | S3 (user, toolchain, limits). Not S2: the machine already stays on, but until S2 a hung kernel or a power cut needs somebody at home |
| Decided | Agents have a GitHub account of their own without write access, and open pull requests from forks. The owner stays the author of the commits (design of `add-t3code`, decisions 1 to 3) |
| Homelab | None for the laptop: its SSH rule exists. A phone would need a new rule |
| Risks | T3 Code's updater and Ansible fight over the version: Ansible installs once and never downgrades. Upstream changes the service: check its documentation again when proposing S4. Telemetry: off by default |
| Local validation | Rendered environment binds to loopback only; checksum and version are asserted; no credential appears in the repository or in Ansible output |
| Rollback | Stop and remove the service with upstream's command, which keeps its data; the other subsystems do not depend on it |

| ID | Criterion |
| --- | --- |
| AC-SKY-T3-BOOT | After a reboot T3 Code answers on loopback before anyone logs in, and its port is closed from the network [HW] |
| AC-SKY-T3-PERSIST | An agent task keeps running through an SSH logout, the TV going off, a gaming session starting and ending, and `moonlightos-maintenance on` and `off` [HW] |
| AC-SKY-T3-REMOTE | From outside the house: VPN, port forward, a task that ends in a pull request, with no other network change [HW] |
| AC-SKY-T3-UPDATE | An update keeps threads and settings, and the documented way back restores the data saved before it [HW] |
| AC-SKY-AGENT-GITHUB | A push to and a merge in the owner's repositories by the agents' account are refused; commits name the owner as author [HW] |
| AC-SKY-T3-REBOOT | What happens to a running thread after a reboot is recorded, not assumed [HW] |

## S5: Resource management

| | |
| --- | --- |
| Objective | A stream stays smooth while agents build and test |
| Motivation | Four cores and 8 GB are shared by a 4K60 stream and everything else |
| Scope | Baseline measurements first; weights and memory limits per user slice (D8), with values per machine in the inventory; a gaming profile applied at session start and removed at session end; limits for parallel builds and containers |
| Non-goals | Killing or freezing agents; a scheduler; limits without a measurement behind them |
| Dependencies | S2 (session seam), S4 (real load) |
| Homelab | None |
| Risks | The gaming profile stays on after a crash: it is runtime-only and set again at each transition. Weights are not enough for the GPU or the memory bus: measured, then a CPU quota while playing |
| Local validation | Render tests; a transition test with stubs that the profile is applied and removed |
| Rollback | Empty the limit variables; the S3 baseline remains |

Acceptance [HW]: the runs are 10 minutes at 4K60, as in the implementation plan.

| ID | Criterion |
| --- | --- |
| AC-SKY-LOAD-STREAM | AC-STREAM-FPS, -DECODE, -JITTER and -SMOOTH pass while a repository build, a test suite with a headless browser and one agent run |
| AC-SKY-LOAD-AGENT | The same load finishes during the stream, no more than *(measure)* times slower than in idle, and no agent is killed |
| AC-SKY-LOAD-OOM | A process that takes all memory in the agent slice is stopped there; SSH logs in within 10 s and the stream goes on |

## S6: Backup and recovery

| | |
| --- | --- |
| Objective | A dead disk costs an evening, not work |
| Motivation | Unpushed branches and T3 Code's history exist only on one SSD |
| Scope | An encrypted restic client for the classes marked "backed up" in S3, with its own repository and credentials; a consistent copy of T3 Code's database; the kiosk user's Moonlight configuration (pairing); a recovery guide for a broken system, a dead disk, new hardware, a bad change and a failed update; a restore test |
| Non-goals | Disk images; backing up caches or credentials; the backup server |
| Dependencies | S4. The server side below |
| Homelab | A repository and credentials for this client; its backup server and firewall accept the client (today only the cluster's nodes may connect); a decision on append-only access and who prunes |
| Risks | The client could delete its backups: append-only if the server supports it. A backup nobody restored: the restore test is an acceptance criterion |
| Local validation | Render tests; the list of included and excluded paths is asserted; no secret in the output |
| Rollback | Disable the timer; the repository on the server stays |

| ID | Criterion |
| --- | --- |
| AC-SKY-RESTORE | A T3 Code thread, an unpushed branch and an uncommitted worktree come back from a backup on a clean Debian 13 virtual machine [HW] |
| AC-SKY-REBUILD | Clean Debian installation, playbook and restore bring the machine back, with the time recorded [HW] |

## S7: Observability

| | |
| --- | --- |
| Objective | Know that Skylab is healthy, and why it was not |
| Motivation | Nobody sits in front of an always-on machine |
| Scope | A metrics exporter and a log agent; service state, memory pressure, disk, temperatures, usage per slice; gaming session state as a metric; an allow-list of journal identifiers |
| Non-goals | Dashboards, alert rules and storage, which the homelab owns; prompts, terminal output, repository contents and agent logs |
| Dependencies | S3; S2 for the session metric |
| Homelab | A way in for metrics and logs. Its monitoring denies ingress by default and is inside the cluster, so it either scrapes the client (one firewall rule) or gets an authenticated endpoint; plus dashboards and alerts |
| Risks | A leak of private content: an allow-list, not a deny-list. The endpoint is down: limited buffer, nothing depends on it |
| Local validation | Render tests; the allow-list is asserted |
| Rollback | Stop two services |

| ID | Criterion |
| --- | --- |
| AC-SKY-MON-DOWN | With the monitoring unreachable for a day, gaming and agents work and the local buffer stays below its limit [HW] |
| AC-SKY-MON-PRIVATE | A marker text in a prompt and in a terminal does not appear in the central logs [HW] |

## S8: Move to the development network

Blocked until the managed switch is installed and the homelab has created the network.

| | |
| --- | --- |
| Objective | Skylab is on its own network, with only the paths it needs |
| Motivation | Agents run untrusted code next to family devices until then |
| Scope | Configurable destination for the TV's magic packet (D5); inventory values; the new host name, if wanted, as a separate step; optional private HTTPS name for T3 Code; removing egress exceptions that the network now handles |
| Non-goals | VLAN tags on the machine; anything on the switch, DNS or firewall |
| Dependencies | S2. Hardware and homelab |
| Homelab | Network, zone and switch port; reservation and DNS name; rules: Skylab to Sunshine (stream and Wake-on-LAN), Skylab to Home Assistant, Admin and VPN to Skylab over SSH, Skylab to the TV for the magic packet with a permanent ARP entry, and whatever S6 and S7 use; private DNS and a certificate if HTTPS is wanted |
| Risks | The TV ignores routed magic packets: relay, or Home Assistant sends them. The address changes and SSH is lost: keep the old rules until the new ones are proven, with someone at the machine |
| Local validation | Helper test: unicast destination used when set, broadcast when not |
| Hardware validation | AC-SKY-NET-TV: the TV wakes from standby across networks after at least 30 minutes; AC-STREAM-* pass; AC-SKY-T3-REMOTE passes; a phone or the TV cannot open a connection to Skylab |
| Rollback | Move the switch port back and restore the old inventory values |

## S9: Move to new hardware

Blocked until a replacement has been bought.

| | |
| --- | --- |
| Objective | Skylab runs on another machine, and the old one can still be provisioned |
| Motivation | More memory and possibly 4K at 120 Hz |
| Scope | Hardware variables of D9 with one profile per machine; AMD graphics and firmware packages, VA-API driver, GPU path; audio and output names; wake, sleep sound and watchdog on the new board; the diagnostics' Intel commands; stream settings and measurements |
| Non-goals | Support for any PC; promises about HDR or 120 Hz before measuring |
| Dependencies | S6 (restore), the machine itself |
| Homelab | A reservation for the new network card, or the old one re-pointed; the ARP entry only if the TV or PC changes |
| Risks | A feature is missing on AMD or the board: the old machine stays ready until all criteria pass. A kernel newer than Debian's is needed: backports, as a separate decision |
| Local validation | Render tests for both profiles |
| Hardware validation | AC-HW-* and AC-STREAM-* on the new machine, separate runs at 120 Hz and with HDR, AC-SKY-REBUILD with the real data |
| Rollback | Connect the old machine again |

## Cross-repository dependencies

What the homelab repository has to provide, and when. Nothing here is requested before the phase starts.
A request is a GitHub issue in the repository that has to act, and says what is needed, from which address, to
which port and why. Both repositories are public, so real addresses and names go to the owner instead. A
homelab change that touches Skylab (address, DNS, firewall, webhook) gets an issue here before it is applied.

| Phase | Homelab change | State on 2026-12-23 |
| --- | --- | --- |
| S2 | none | the webhook and its automation are in place |
| S3 | none | agents need no private service, and the machine refuses their traffic itself |
| S4 | none for the laptop; a rule and a route for each further device | in place for the laptop: SSH rule and route over the VPN (homelab PRs #287 and #290), with key login and a port forward to loopback tested from outside |
| S6 | backup repository, credentials, server and firewall access | the server accepts only the cluster's nodes |
| S7 | scrape rule or authenticated endpoint, dashboards, alerts | ingress is denied by default |
| S8 | network, zone, switch port, reservation, DNS, firewall rules, ARP entry | planned in homelab issue #289; the network does not exist yet and waits for the managed switch |
| S9 | reservation for the new network card | not needed yet |
