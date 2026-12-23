# Proposal

## Why

The living-room PC is to become an always-on personal computing hub: game streaming, AI agents and
remote development on one Debian machine. The repository describes a single-purpose console that
sleeps whenever nobody plays, so the machine's purpose, the ownership boundary with the homelab
repository, and the order of the work have to be settled before any role changes.

## What Changes

This is the first, independently deliverable step of the evolution. It sets the direction and changes
nothing on the client.

- **Identity.** The repository describes itself as **Skylab**, the platform. **MoonlightOS** stays the
  name of the gaming subsystem, with its logo, commands, units, paths, package revision and HDMI input
  name.
- **Architecture document.** A new `docs/architecture.md` covers the subsystems, the two lifecycles
  (operating system, gaming session), the ownership split with the homelab repository, and the
  contracts between them.
- **Roadmap.** A new `docs/roadmap.md` holds the phases S1 to S9 with scope, dependencies, risks,
  acceptance criteria and rollback, drafted in this change's [`roadmap.md`](roadmap.md). Each later
  phase becomes its own OpenSpec change when it is ready to build.
- **Agent context.** `AGENTS.md` and `openspec/config.yaml` describe the platform, and tell agents
  which MoonlightOS names must not be renamed.
- **Repository rename.** A checklist for renaming the GitHub repository to `skylab`, with checks and a
  rollback. The owner does the rename after the merge.

Phase: S1 of the new roadmap. It is outside phases 0 to 3 of `docs/implementation-plan.md`, which stay
as the gaming subsystem's plan and record.

### Out of scope

- Any change under `ansible/`, `packaging/` or `scripts/`. Always-on operation (S2), agents (S3, S4)
  and everything after them are described here and built in later changes.
- The client's hostname, DNS name, DHCP reservation and network. The rename does not depend on them.
- The homelab repository. What it has to provide is listed, not changed.
- Moving or renaming existing docs, roles, inventory groups or variables.
- Editing archived changes in `openspec/changes/archive/`.

## Capabilities

### New Capabilities

- `platform-identity`: which names belong to the Skylab platform and which to the MoonlightOS gaming
  subsystem, and what an identity change may and may not touch.
- `infrastructure-boundary`: what Skylab may assume about the network and services the homelab
  repository owns, and how the two repositories integrate.

### Modified Capabilities

None. Requirements for always-on operation change `power-control`, `power-events`, `power-sounds`,
`boot-screen` and `kiosk-session`, but specs record what the system does now, so those deltas belong to
S2.

## Impact

- **Files:** `README.md`, `AGENTS.md`, `openspec/config.yaml`, `docs/implementation-plan.md` (a pointer
  and one criterion), new `docs/architecture.md` and `docs/roadmap.md`.
- **Client:** none. The next playbook run must report `changed=0`.
- **GitHub:** repository name and description. Redirects cover the old URLs. The repository has no
  webhooks, deploy keys, releases or environments, and no tracked file contains its own URL.
- **Local machines:** the Git remote URL. The local checkout directory keeps its name for now, because
  worktrees, T3 Code projects and agent memory are tied to its path.
- **[HW] checks:** one playbook run after the merge that reports `changed=0`, which confirms that the
  client was not touched.
- **Other open changes:** `trial-drm-renderer`, `start-kiosk-without-network`,
  `fix-kiosk-logs-and-pair-exit` and `apply-moonlight-package-updates` are unaffected. The first two
  should be closed before S2 starts (see `roadmap.md`).
