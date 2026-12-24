# Design

See [`proposal.md`](proposal.md) for the motivation. This change answers the open question "Docker or Podman,
and which tool pins the toolchain?" of the archived change `evolve-moonlightos-into-skylab`.

## Context

What the repositories need, read on 2026-12-24:

| Repository | Needs | Pins its own tools with |
| --- | --- | --- |
| skylab | Python, Ansible, yamllint, ShellCheck, Node.js for OpenSpec | `requirements-dev.txt` |
| homelab | 18 command-line tools, Python, Node.js, SQLite, yamllint, `docker` | `aqua.yaml`, `uv.lock` |
| others of the owner | Node.js and pnpm; Go; `docker` | `package.json`, `go.mod` |

Debian 13 has Node.js 20, which is no longer supported upstream, and GitHub CLI 2.46 from 2024. Git, Podman 5.4,
Python 3.13 and yamllint are recent enough and get Debian's security updates.

A prototype ran on a disposable Debian 13 machine (arm64, OrbStack) with the role `agent_host` applied and a
second network namespace playing the home network:

| Case | Result |
| --- | --- |
| Rootless containers on Podman's default, a named and the machine's own network → home network, IPv4 and IPv6 | refused |
| The same → Internet, names through DNS | works |
| Container with another user ID on the machine's network → home network | refused |
| Published port, from the machine | works |
| Published port, from the home network | times out |
| Container's processes | inside the agent user's slice, so inside its limits |
| A checksum changed by hand | `aqua` refuses to install |
| Second `aqua` run | no output, nothing done |
| `scripts/validate.sh` of skylab | passes, nothing skipped |
| `make validate` of homelab | passes, apart from the points below; peak memory of the account 2.7 GB, file cache included |

In the homelab's checks three things failed at first. Tests with a 15 s limit timed out while `aqua` was still
downloading a tool, and passed once it was there. The Terraform provider lock has no hash for arm64, which the
client is not. The log tests need the change named in the proposal.

## Goals / Non-Goals

**Goals:**

- A repository's own pins decide. The machine only provides what is needed to read them.
- Nothing that runs as root is added.

**Non-Goals:**

- Protecting agents from their own tools. An agent can change everything in its home, including these tools.
- The same versions as on the laptop.

## Decisions

### 1. Podman, rootless, from Debian

Podman needs no daemon and no third-party package source, and Debian maintains it. Its network helper runs as
the agent user, so the existing rules apply without a change.

- The Docker **client** from Debian (`docker-cli`) talks to Podman's user socket through `DOCKER_HOST`.
- Rejected: `podman-docker`, a script named `docker`. `docker info --format '{{.ServerVersion}}'` fails with
  it, and the homelab's tests then skip themselves silently.
- Rejected: Docker's own packages. They need another package source and bring a daemon of root that then has to
  be switched off. Docker in rootless mode has the same user ID behaviour as Podman.
- Podman's services for root are masked, so that no container service of root can be started by a connection.
  So is `netavark-firewalld-reload`, which Debian's package starts as root and which only serves firewalld.
- Accepted limit: `kind` clusters are not a goal. Their support for rootless Podman is experimental.

### 2. `aqua` pins the tools

The homelab and the laptop already use `aqua`. It finds the `aqua.yaml` of the repository it is called in,
downloads a tool at its first use and checks it.

- One binary of `aqua` itself, at a pinned version with its checksum, owned by root.
- The default set is in `/etc/skylab/aqua/`, owned by root: the configuration and the checksum file, with
  checksums required. It applies where a repository names no version of its own.
- Ansible installs the default set as the agent user. The downloads go through the network rules like
  everything else.
- Rejected: `mise`. It reads more kinds of version files, but not `aqua.yaml`, so the homelab's pins would exist
  twice.
- Rejected: NodeSource and GitHub's package sources. Two more keys that root trusts, one version per machine.
- Rejected: Debian's Node.js, see Context.

### 3. A small default set

Node.js 24 (the long-term release both repositories work with), pnpm, uv, GitHub CLI, ShellCheck. Exact versions
are chosen when the change is implemented. The prototype used `aqua` 2.66.7 with registry v4.610.0.

- Python is Debian's; `uv` creates environments and fetches other versions.
- Ansible and yamllint for skylab come from `requirements-dev.txt` in a virtual environment.
- OpenSpec is an npm package, which `aqua` does not cover. It is installed into the agent user's home with
  `npm`, at an exact version and without install scripts. Its own dependencies are not pinned, as in CI.
- A missing system package is an entry in the role's list, through a pull request. For a one-off need an agent
  uses a container.

### 4. One environment file, read in two places

`~/.config/environment.d/50-skylab.conf` sets `PATH`, `AQUA_GLOBAL_CONFIG`, `NPM_CONFIG_PREFIX` and
`DOCKER_HOST`. systemd reads it for the agent user's services, which is how T3 Code will get it. The first line
of `~/.bashrc` reads the same file, before the point where Debian's version stops for commands over SSH.

- Rejected: `/etc/environment` or `/etc/environment.d`. They also apply to the kiosk user.

### 5. No credentials, and what S4 must decide first

Without credentials an agent can clone public repositories and run their checks, which is enough to accept this
change.

**Finding for S4.** D6 says that merging stays a human decision and that rulesets enforce it. Today they do not:
`main` of both repositories requires a pull request but no approval, and the homelab's requires no check either.
A token that may push branches may also merge. In the homelab, a merge to `main` reaches the cluster.

Recommendation: a GitHub account of its own for agents, one required approval on `main`, and a bypass for the
owner's pull requests. The agents' account cannot approve its own work, so the rule holds. With a token of the
owner's account GitHub cannot tell the two apart. S4 decides this before any sign-in.

## Risks / Trade-offs

- **The pinned tools get no automatic updates.** → They run without rights and inside the network rules. Raising
  a version is a small pull request; Renovate, which the homelab uses, can be added later.
- **A download fails while Ansible installs.** → The run fails and is repeated; what was downloaded stays.
- **Tools and images fill the disk.** → 213 GB are free. `docs/agent-host.md` says how to clean up; an alert is
  S7.
- **The rehearsal machine is arm64.** Emulated x86-64 machines in OrbStack cannot start rootless containers. →
  Roles are rehearsed there with the architecture check removed in a temporary copy; the container cases are
  repeated on the client.
- **2.7 GB for one homelab check** while a stream runs. → Inside the limit of 75%. Whether the stream notices is
  measured in S5.

## Migration Plan

1. Merge. Dry run, then `--tags agent_host` on the client, then a full run with `changed=0`, each approved by the
   owner.
2. Remote [HW] checks.

Rollback: the additions to the removal steps in `docs/agent-host.md`. The account, its rules and the console do
not depend on the tools.
