# AGENTS.md

Instructions for any coding agent working in this repository (Codex, Claude Code, OpenCode, others).
This file is the single source of truth: `CLAUDE.md` only imports it. Keep it to about one page; put
details in `docs/` and point to them from here.

## What this is

Skylab provisions one Debian 13 machine (Lenovo M720q Tiny) that is becoming an always-on hub for game
streaming, AI agents and remote development. Its gaming subsystem, **MoonlightOS**, is what exists
today: a TV game-streaming client that boots straight into Moonlight Qt and no longer sleeps
(`power_always_on`). A gaming session lifecycle on top of that, and agents, are planned. The repository
is Ansible roles, shell helpers, systemd units and docs. There is no application code and no hardware
in CI, so most behaviour is only proven on the machine.

## Commands

| Purpose | Command |
| --- | --- |
| All local checks (run before saying a task is done) | `scripts/validate.sh` |
| Validate specs and changes | `openspec validate --all --strict` |
| List open changes | `openspec list` |
| Build the Moonlight Qt package (Docker, slow) | `scripts/build-moonlight-deb.sh` |
| Apply to the client (needs the real machine; ask first) | `cd ansible && ansible-playbook site.yml --ask-become-pass` |

`scripts/validate.sh` must end with `All local checks passed.` Quote its last lines when you report.
Tools that are missing locally are skipped; CI (`.github/workflows/validate.yml`) runs all of them.

## Where things are

- `README.md`: overview, layout, operating the client.
- `docs/architecture.md`: read before you add a role, name something, or change anything that talks to
  the TV, the gaming PC, Home Assistant or the network. Subsystems, homelab ownership, contracts, names.
- `docs/roadmap.md`: platform phases S1 to S9 (planned work, not current behaviour).
- `docs/implementation-plan.md`: MoonlightOS phases and acceptance criteria (AC-* IDs), [HW] register.
- `docs/ai-workflow.md`: how work flows from idea to merged change, and the skills that drive it.
- `openspec/specs/`: what the system does now. `openspec/changes/`: proposed and in-progress changes.
- `ansible/roles/`: `base` on every host, then `hardware`, `boot`, `moonlight`, `kiosk`, `power` on the group
  `moonlight_clients`, then `agent_host` and `t3code` on `agent_hosts` (`docs/agent-host.md`, `docs/t3code.md`), in that order.

## How to work

- Non-trivial changes (new behaviour, a new role, a changed default) go through OpenSpec: propose,
  wait for human review of the proposal, apply, verify, archive. Typo and doc fixes do not need a change.
- One change per branch. Never push to `main`; open a PR (a ruleset on `main` enforces this and a
  green `validate` check). Do not merge your own PR unless the user explicitly asks you to.
- When a session ends mid-change, leave `tasks.md` checkboxes accurate so any other agent can resume.

## Rules

- Repository files are in English.
- Mark work as **[LOCAL]** (provable with `scripts/validate.sh`) or **[HW]** (needs the M720q, TV,
  controller or Sunshine host). Never report a [HW] item as done or passing from desk work.
- No real IP addresses, hostnames, users or secrets. Examples use 192.0.2.0/24 or 198.51.100.0/24.
  `ansible/inventory/hosts.yml` and `host_vars/` are local only and git-ignored.
- Gaming identifiers keep their MoonlightOS or Moonlight names (commands, units, paths, variables, the
  `moonlight_clients` group); new platform-wide ones start with `skylab-`. Which name is which:
  `docs/architecture.md#names`.
- Roles must stay idempotent: a second playbook run reports `changed=0`.
- Pin upstream versions, tags and commits; do not bump them unless the change is about that.
- Do not run `ansible-playbook` against a real host, `sudo`, or the package build unless asked.

## Things agents get wrong here

- Moonlight Qt is built locally from upstream's packaging recipe; there is no apt package to install,
  and the AppImage lacks DRM/EGLFS. Do not "simplify" this.
- The qmake options `embedded` and `gpuslow` are not used; their effects are set at run time
  (`HAS_DESKTOP_ENVIRONMENT=0`, `GL_IS_SLOW`). See `docs/moonlight-qt-on-debian.md`.
- No Steam, Gamescope or desktop environment in the default session; `cage` is only the fallback.
- Site settings (session type, renderer, EGLFS output, bitrate, ALSA PCM, package version and
  checksum) live in `ansible/inventory/group_vars/moonlight_clients.yml`, which overrides the role
  defaults. Changing only a role default has no effect.
- Files under `.agents/skills/` are installed by tools. Do not edit them by hand; see
  `docs/ai-workflow.md#updating-skills`.

When an agent makes the same mistake twice, add a line to this section.
