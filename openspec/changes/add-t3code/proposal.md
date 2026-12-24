# Proposal

## Why

The agent account has a boundary and tools, but no agent. This change puts T3 Code and the agents into it, so that
work can be started and followed from the laptop while the laptop itself sleeps. Agents need to open pull requests.
The owner decided on 2026-12-24 that they must not use the owner's GitHub account.

## What Changes

- **T3 Code as a background service** of the agent user, by its own installer, at a pinned version with a checksum.
  It starts at boot, listens on loopback only, and is reached through SSH. T3 Connect and telemetry are off through
  a policy file that agents cannot change.
- **Claude Code, Codex and OpenCode** at pinned versions, next to the tools that `aqua` already installs.
- **A GitHub account of their own for agents, without write access to the owner's repositories.** They push to
  forks and open pull requests from there. GitHub refuses a merge or a push by them, whatever the branch rules say.
- **The owner as author, the agents' account as committer.** Both names come from the private inventory;
  without them Git refuses to commit.
- **Instructions** for the sign-ins, connecting the laptop, updating, going back, and removing it all.

Phase: S4 of `docs/roadmap.md`.

### Out of scope

- Access from a phone, T3 Connect, and any HTTPS address. They would need a new rule in the homelab or a relay.
- Agents that deploy, and any credential for the homelab's cluster, Terraform or network.
- Agents on the laptop. They still use the owner's account, see `design.md`, open questions.
- Limits while a game is streamed, and more memory for the T3 Code service (S5). Backups of its data (S6).
- T3 Code's own browser on the server. It needs system packages and an AppArmor profile that nobody asked for yet.

### What the owner has to do

Create the agents' GitHub account, sign in to GitHub, Claude and Codex once on the machine, and approve the first CI
run of the agents in each repository. No password or token goes through Ansible or this repository.

### [HW] checks

AC-SKY-T3-REMOTE, AC-SKY-T3-UPDATE, a new AC-SKY-AGENT-GITHUB and `changed=0` can be done over the VPN.
AC-SKY-T3-BOOT, AC-SKY-T3-REBOOT and the part of AC-SKY-T3-PERSIST with a gaming session need somebody at home.

## Capabilities

### New Capabilities

- `remote-development`: T3 Code on the machine: how it runs, who reaches it, and who updates it.
- `agent-identity`: who agents are on GitHub and in Git, and what they cannot do there.

### Modified Capabilities

None. The agents' command-line programs follow the existing rules of `agent-toolchain`.

## Impact

- **Code:** new role `t3code`; role `agent_host` (three tools, Git identity); `site.yml`, `group_vars`, tests.
- **Client:** about 0.5 GB for T3 Code and about 0.2 GB of memory when idle (measured on a disposable arm64 machine),
  plus the agents' programs. No unit of the console changes.
- **GitHub:** a new account and two forks. No setting of the owner's repositories changes.
- **Homelab:** nothing to do.
- **Order:** S2 is not required. The machine already stays on; without S2 a hung kernel or a power cut still needs
  somebody at home. `add-agent-host` and `add-agent-toolchain` are archived before this change.
- **Docs:** new `docs/t3code.md`; `docs/agent-host.md`, `docs/architecture.md`, `docs/roadmap.md`,
  `docs/implementation-plan.md`, `README.md`.
