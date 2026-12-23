# Proposal

## Why

AI agents run generated and third-party code, and Skylab sits on the family's network next to the TV and
other devices. The boundary they run in has to exist before any agent or tool is installed. Nobody is at
the machine for now and all work is done over the VPN, so the change must also be safe to apply without
someone who can plug in a keyboard.

## What Changes

- **Capabilities by inventory group.** `site.yml` becomes three plays: `base` for every host, the
  MoonlightOS roles for `moonlight_clients`, and a new role `agent_host` for a new group `agent_hosts`.
  This step alone changes nothing on the client, and existing private inventories keep working.
- **Agent user.** One unprivileged account, `agent`, without sudo, with a private home, a workspace and a
  user manager that starts at boot.
- **Network egress.** The agent user reaches the Internet and the machine's DNS server, and nothing on
  private networks, over IPv4 or IPv6. The network cannot reach servers that agents start either.
- **Memory and process limits** for everything the agent user runs, so that SSH and the console survive a
  runaway build.
- **SSH.** Key logins only, for an explicit list of users. **BREAKING** for anyone who logs in with a
  password today. A change of the SSH configuration is undone by itself unless a new login proves that it
  works.
- **Security updates** are installed automatically. Reboots are announced, never automatic.

Phase: S3 of `docs/roadmap.md`, its first of two changes. The second, `add-agent-toolchain`, installs Git,
the GitHub CLI, rootless containers and the pinned toolchain inside this boundary.

### Out of scope

- Tools for agents, and T3 Code with the agents' command lines (S4).
- Tuning CPU, I/O or memory against a running stream (S5). The limits here only protect the machine.
- A firewall for other users or for the machine as a whole.
- Any change in the homelab repository. It confirmed on 2026-12-23 that none is needed.
- The gaming session and `power_always_on` (S2).

### [HW] checks

AC-SKY-GROUPS, AC-SKY-AGENT-USER, AC-SKY-EGRESS (without the container part, which belongs to the second
change), AC-SKY-SSH-KEYS and `changed=0` on the second run can be done over the VPN. One check needs
someone at home: that everything is in place after a reboot.

## Capabilities

### New Capabilities

- `agent-host`: the account agents run in, what it can reach on the machine and on the network, and how
  much memory it may use.
- `security-updates`: which updates are installed without an operator, and how a needed reboot is
  announced.

### Modified Capabilities

- `client-provisioning`: groups select what a host gets; the role order covers all roles.
- `remote-maintenance`: key logins only, a list of allowed users, and SSH changes that undo themselves.
- `repository-validation`: the address check accepts the well-known private blocks written as whole
  networks, because the egress rule has to name them.

## Impact

- **Code:** `ansible/site.yml`, `ansible/roles/base`, new `ansible/roles/agent_host`, new
  `group_vars/all.yml` and `group_vars/agent_hosts.yml`, the example inventory, tests, and the address
  check in `scripts/validate.sh`.
- **Private inventory:** the host is added to `agent_hosts`, and the agent user's public key is set.
- **Client:** a new user, one firewall table, `unattended-upgrades`, a stricter SSH configuration. The
  kiosk is not restarted.
- **Docs:** new `docs/agent-host.md`; `docs/roadmap.md`, `docs/architecture.md`,
  `docs/implementation-plan.md` and `README.md` are updated.
- **Other open changes:** `keep-client-awake` waits for a reboot test at home; the reboot check here can
  use the same reboot.
