# Design

See [`proposal.md`](proposal.md) for the motivation. This change carries out decisions D1, D2, D6 and D8 of
the archived change `evolve-moonlightos-into-skylab`.

## Context

Read from the client and the homelab on 2026-12-23, without changing either:

- 4 cores, 7.8 GB of memory of which 7.0 GB is available while the kiosk streams, 8 GB of swap, 213 GB of
  free disk. `/tmp` is in memory, up to half of it.
- Debian 13.8, nftables installed and its service off, no `unattended-upgrades`, no Git, no containers.
- The administrator has keys installed, and Ansible logs in with one. Password logins are still allowed.
- **Nobody is at the machine.** SSH over the VPN is the only way in. A mistake that closes it lasts until
  someone is home.
- The router already drops most traffic from this network to others, but it lets the whole network reach
  Home Assistant, Sunshine on the gaming PC and a few game servers. It does not see traffic inside the
  network at all, which includes the TV.
- The router gives out no IPv6, yet the client has a local (ULA) IPv6 address and a route from some other
  device on the network. Neighbours may therefore be reachable over IPv6 past every router rule.
- DHCP gives one DNS server, the network's gateway.
- No private service (registry, package cache, Git server) is needed by agents.

A prototype of the egress rule ran in a disposable Debian 13 container with a second network namespace
playing the home network:

| Case | Result |
| --- | --- |
| Agent user → home network | refused at once |
| Subordinate user ID of the agent (a container on the host's network) → home network | refused |
| Agent user → Internet, → loopback, → a service on the machine's own address | works |
| Administrator → home network | works |
| Home network → a server of the agent user listening on all addresses | times out |
| Home network → SSH login as the agent user | works |
| Port forward over that login to loopback | works |
| Port forward over that login to the home network | refused |

## Goals / Non-Goals

**Goals:**

- Every step can be applied and undone over SSH, without anyone at the machine.
- The boundary fails closed: without the rules, agent services do not run.
- The console does not notice any of it.

**Non-Goals:**

- Isolation between agents. They share one account (D6).
- Protection against a kernel exploit. Security updates reduce that risk; only a second machine removes it.
- Controlling which Internet hosts agents talk to.

## Decisions

### 1. Three plays, and the group step ships first

`site.yml`: `base` on `moonlight_clients:agent_hosts`, then the five gaming roles on `moonlight_clients`,
then `agent_host` on `agent_hosts`. Splitting the play and adding the group is a pull request of its own and
is applied first. Its expected result is `changed=0`, so any difference is a mistake in the split and not
hidden among real changes.

- Role variables are shared inside a play only. `base` reads one variable of another role, `kiosk_user`, and
  has a default for it, so the split does not change its output.
- Ansible warns that the group `agent_hosts` does not exist in older private inventories. That is harmless.

### 2. An allow-list for SSH replaces the kiosk's deny line

`base` writes `AllowUsers` with the administrator (`ansible_user` by default) in its drop-in. `agent_host`
adds its own drop-in with `AllowUsers agent`; sshd adds up the lists of all files (checked with
`sshd -T`). The line `DenyUsers <kiosk user>` goes away: an account that is not listed is refused, and
`base` no longer needs to know the kiosk exists.

- Rejected: a second deny line per account. Every new account would be open until someone remembers it.
- The console login prompt in maintenance mode still takes the password. Only SSH refuses it.

### 3. SSH changes are "commit confirmed"

Only when the rendered file differs from the installed one:

1. check that the administrator is on the list and has an authorised key;
2. copy the current drop-ins to `/run` and start a transient systemd timer that puts them back and reloads
   sshd after 5 minutes;
3. install the new file, validated by `sshd -t`, and reload sshd right away instead of in a handler;
4. drop Ansible's connection and log in again, which can only succeed with the new configuration;
5. stop the timer.

The timer runs on the machine, so it also works when the VPN or the laptop is what fails.

- Rejected: keeping a second session open by hand. It helps the person who thinks of it, and not at all when
  the connection itself drops.
- The firewall table needs no such timer. Its rules match only the agent's user IDs, so they cannot affect
  the administrator's connection. A check refuses an agent user ID that belongs to another account.

### 4. The egress rule matches user IDs, statelessly

One nftables table of its own, `skylab_agent`, with one output chain. In order: everybody else passes;
loopback passes; DNS to the machine's own servers passes; exceptions from the inventory pass; all other IPv6
and all private, shared, link-local, multicast and reserved IPv4 is logged (rate-limited) and rejected, TCP with a
reset: the ICMP answer alone took a second to end an attempt over IPv6.

- **User IDs.** The account's ID and its range of subordinate IDs are fixed in the role, because a container
  that shares the host's network opens connections under a subordinate ID. A rule for the account's ID alone
  would miss it.
- **No "established" exception.** The usual `ct state established accept` would let agents answer
  connections from the home network, and so publish their servers there. Without it the replies are refused.
  SSH logins as the agent user still work, because sshd's sockets belong to root.
- **All IPv6 is refused**, not only local ranges. The machine has no IPv6 route to the Internet, so nothing
  is lost, and a future public prefix would otherwise open the neighbours.
- **DNS servers** come from the machine's facts at each run. If DHCP later gives another server, agents lose
  DNS until the next run, which is the safe side.
- Rejected: matching the agent's cgroup. The rule needs the cgroup to exist when it loads, which is not the
  case at boot.
- Rejected: Debian's `nftables.service`. Its default file starts with `flush ruleset`, which would delete the
  tables of others, for example of containers.
- Rejected: a filter in the router only. It cannot see traffic inside the network, or tell agents from the
  kiosk, which needs Sunshine, Home Assistant and the TV.

### 5. The rules are a condition for the agent's services

A oneshot unit, `skylab-agent-egress.service`, loads the table and deletes it when stopped. A drop-in for the
agent's `user@<id>.service` has `Requires=` and `After=` on it, so the user manager, and with it T3 Code in
S4, neither starts nor stays up without the rules. A changed rule set is loaded with a reload, in one nftables
transaction, and does not stop anything.

Accepted limit: a person who logs in over SSH as the agent user while the rules are broken still gets a
shell. That is an administrator doing repairs, not an agent.

### 6. Limits on the user slice

A drop-in for `user-<id>.slice` sets `MemoryMax` 75%, `MemorySwapMax` 2 GB and `TasksMax` 4096. All are
variables. At 75% about 2 GB remain for the console, SSH and the system, and a stream uses less than that
today. Percentages follow the machine when it is replaced (S9). CPU and I/O weights wait for measurements in
S5.

- Rejected after the rehearsal: a `MemoryHigh` of 60% below the maximum. The kernel slows a process down so
  much above it that a runaway one never reached the maximum in six minutes, and every other process of the
  account hung with it. With the maximum alone it is stopped within seconds.
- Changed limits need a push: after a `daemon-reload` a running slice keeps the old ones until something
  starts in it, so the role starts `/bin/true` there.

Files in `/tmp` count as memory of the process that writes them, so they are inside the limit. Large build
directories belong in the home directory; the documentation says so.

There is no disk quota. The file system keeps 5% for root, so the journal and SSH survive a full disk, but
the kiosk user could not write. With 213 GB free this waits for the disk alert in S7.

### 7. Account and workspace

`agent`, with a fixed user ID, a locked password, `/bin/bash`, home mode 0700, no supplementary groups,
lingering on, and `~/src` for clones. The administrator enters with
`sudo machinectl shell agent@`, which gives a proper user session. Public keys for logins from the laptop
come from the private inventory; without one the account has no SSH access. They are in
`/etc/skylab/agent-authorized-keys`, which belongs to root, so an agent cannot let anybody else in.

A login name says nothing about the owner, so it can be a public default and stays configurable.

### 8. Security updates in `base`

`unattended-upgrades` limited to Debian's security archive, with automatic reboots off, and a login message
when `/run/reboot-required` exists. It belongs to `base`, because a gaming-only machine that is always on
needs it as much.

- The risk is an update of Mesa or a codec library that upsets the stream. The running Moonlight keeps the
  old library until it restarts, and the security archive changes such packages rarely.

### 9. Address check

`scripts/validate.sh` compares bare addresses. It will also read a following prefix length, and accept
exactly the reserved blocks that the rule names. A single private address, a smaller subnet or a block
without its prefix still fails.

## Risks / Trade-offs

- **Lock-out while nobody is home** → decision 3, a rehearsal on a disposable machine that includes a forced
  lock-out, and the group step first.
- **The rehearsal machine is not the client.** OrbStack on the workstation shares its kernel with its other
  machines, and runs x86-64 emulated. → It proves roles, sshd, systemd ordering and rules. The [HW] checks
  repeat the network cases on the client.
- **A reboot is the least proven step.** → It is the only check that waits for someone at home. Until then,
  no reboot; the rules and services were loaded by the same units a boot uses.
- **An agent needs a private address one day** → an exception in the inventory, one address and port each.
- **The rules hide a real problem as "connection refused"** → each refusal is in the journal under the prefix
  `skylab-agent-egress`, and `docs/agent-host.md` starts its troubleshooting there.
- **Unattended updates while a stream runs** → they run once a day in the early morning.

## Migration Plan

1. Merge the group step. Dry run, then a run from `main` on the client: `changed=0` (AC-SKY-GROUPS).
2. Rehearse the rest on a disposable Debian 13 machine: a full run, a second run, a forced lock-out.
3. Merge the rest. Add the host to `agent_hosts` in the private inventory.
4. Dry run with `--diff`, then `--tags base` (SSH and updates), then `--tags agent_host`, each approved by the
   owner, then a full run with `changed=0`.
5. Remote [HW] checks. The reboot check waits for someone at home.

Rollback of each part, over SSH: `base_ssh_disable_password_auth: false`; the updates setting off;
`systemctl disable --now skylab-agent-egress`, which stops the agent's services too; `userdel` as described in
`docs/agent-host.md`. The gaming roles are not touched by any of them.
