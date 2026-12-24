# Proposal

## Why

The agent account exists and is empty: no Git, no Node.js, no containers. T3 Code and the agents (S4) need
these tools, and without `sudo` an agent cannot install system packages itself. The tools have to work inside
the boundary that is already in place, so this is also the first test of that boundary with real containers.

## What Changes

- **System packages** for the agent account, from Debian: Git, make, SQLite, yamllint, Podman and the Docker
  command-line client.
- **Rootless containers.** Podman runs as the agent user. The `docker` command talks to that Podman, so
  repositories that call `docker` work. There is no Docker daemon and no container service of root.
- **One tool that pins versions, `aqua`**, with a small default set: Node.js, pnpm, uv, GitHub CLI and
  ShellCheck. A repository with its own `aqua.yaml` gets its own versions. Checksums are in this repository,
  and a download that does not match is refused.
- **OpenSpec's CLI** at the version both repositories use.
- **The same environment** for SSH logins, commands over SSH and the agent user's services.

Phase: S3 of `docs/roadmap.md`, its second and last change.

### Out of scope

- **Credentials of any kind.** Signing in to GitHub, Git's name and e-mail, and how agents open pull requests
  belong to S4. This change works with public repositories only. `design.md` records a finding that S4 needs.
- T3 Code, Claude Code, Codex and OpenCode (S4).
- Terraform, kubectl, Helm and Go as machine-wide tools, although the roadmap lists the first three. The
  repositories that use them pin their own versions, and `aqua` installs those.
- Playwright's system packages, also on the roadmap. No repository uses it today.
- A size limit for caches and images (disk alert in S7).
- Changes in the homelab repository. It needs one line in its tests, see Impact.

### [HW] checks

AC-SKY-EGRESS with real containers, a new AC-SKY-TOOLCHAIN (the checks of both repositories pass as the agent
user), `changed=0` on the second run, and that the kiosk does not restart. All can be done over the VPN.

## Capabilities

### New Capabilities

- `agent-toolchain`: the tools agents find in their account, how versions are pinned, and how containers run.

### Modified Capabilities

None. The rules for containers are already part of `agent-host`.

## Impact

- **Code:** role `agent_host` (new task file, `aqua` configuration with checksums), `group_vars`, tests.
- **Client:** about 50 new Debian packages (under 300 MB) and about 1 GB in the agent user's home. No unit of the
  console is touched.
- **Updates:** Debian's packages get security updates automatically. The pinned tools do not: a new version is
  a pull request here.
- **Homelab:** its log tests run containers under the caller's user ID, which means someone else in a rootless
  engine, and then cannot delete their files. With root inside the container all of them passed. A request
  follows once this proposal is accepted; until then its other checks work.
- **Docs:** `docs/agent-host.md`, `docs/roadmap.md`, `docs/architecture.md`, `docs/implementation-plan.md`,
  `README.md`.
