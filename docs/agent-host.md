# The agent host

A machine in the inventory group `agent_hosts` has an account, `agent`, in which AI agents work. This page is
for the person who operates it. The account has [tools](#tools), but no agent and no login to GitHub or anything
else yet: T3 Code, the agents and their credentials are [S4](roadmap.md).

Agents run code that nobody has read, so the account has a boundary around it:

| | The agent user |
| --- | --- |
| Rights | no `sudo`, no password, no extra groups; cannot read other users' homes |
| Network | reaches the Internet and the DNS server; **nothing on private networks** and no IPv6 outside the machine |
| Its own servers | reachable from the machine itself and through an SSH port forward, not from the home network |
| Memory and processes | one limit for everything it runs; at the limit the kernel stops the largest process |
| Without the network rules | its services do not run |

It does not protect agents from each other, limit which Internet hosts they talk to, or stop a kernel exploit.

## Setting it up

1. Add the host to the group `agent_hosts` in `ansible/inventory/hosts.yml`. A console stays in
   `moonlight_clients` as well.
2. Put the public keys that may log in into `ansible/inventory/host_vars/<host>.yml`. Both files are ignored
   by Git.

   ```yaml
   agent_host_authorized_keys:
     - ssh-ed25519 AAAA... laptop
   ```

3. Run the playbook, first with `--check --diff`. `--tags agent_host` applies only this part.

Other settings are in `ansible/inventory/group_vars/agent_hosts.yml` and in the defaults of the role
`agent_host`.

## Working in the account

| You want to… | Command |
| --- | --- |
| Log in from the laptop | `ssh agent@<address>` |
| Enter it as the administrator | `sudo machinectl shell agent@` (not `sudo -iu agent`, which has no user session for `systemctl --user`) |
| Open a development server in the laptop's browser | `ssh -L 3000:127.0.0.1:3000 agent@<address>`, then `http://127.0.0.1:3000` |

- Clones belong in `~/src`.
- `/tmp` is in memory and counts towards the memory limit. Put large build directories in the home directory.
- The keys are in `/etc/skylab/agent-authorized-keys`. `~/.ssh/authorized_keys` of the agent user is not read,
  so an agent cannot let anybody else in.
- There is no disk quota; see [cleaning up](#cleaning-up).

## Tools

| Tool | Comes from | New versions |
| --- | --- | --- |
| Git, make, curl, jq, SQLite, yamllint, Podman, the `docker` command | Debian | security updates every morning |
| Node.js, pnpm, uv, GitHub CLI, ShellCheck | [`aqua`](https://aquaproj.github.io/), checked against checksums in this repository | a pull request here |
| OpenSpec | npm | a pull request here |

They are the same in a login shell, in a command over SSH and in a service of the agent user.

**A repository's own versions come first.** Inside a repository with an `aqua.yaml`, a command listed there runs
at that version and is downloaded at its first use. `aqua install` in the repository downloads all of them at
once, which helps tests with short time limits.

**Something is missing?** Without `sudo` an agent cannot install Debian packages. For one task, use a container.
For good, add a Debian package to `agent_host_tool_packages`, or a tool to
`ansible/roles/agent_host/files/aqua.yaml`.

**Raising a version** (on the laptop, with `aqua` installed):

1. Change it in `ansible/roles/agent_host/files/aqua.yaml`.
2. Run `scripts/update-agent-tools.sh`, which writes the new checksums. `scripts/validate.sh` fails without them.
3. Open a pull request, and after the merge run the playbook with `--tags agent_host`.

`aqua` itself is `agent_host_aqua_version` with its checksums in the role's defaults. OpenSpec must match
`.github/workflows/validate.yml`.

## Containers

`docker` and `podman` both use a Podman engine that belongs to the agent user and starts on demand. There is no
Docker daemon, and root's container services are masked.

- Containers have the same network rules and share the same limits as everything else in the account.
- A port published on all addresses answers on the machine and through an SSH port forward, not from the home
  network.
- **Files in mounted directories:** root in a container is the agent user outside. Any other user ID in a
  container, also one set with `--user`, belongs to nobody the agent user can act for. Files it writes can only
  be deleted with `podman unshare rm -r <path>`.

### Cleaning up

```sh
podman system prune --all        # as the agent user: stopped containers and all unused images
du -sh ~/.local/share/* ~/.cache # what else takes space
rm -r ~/.local/share/aquaproj-aqua && aqua install --all   # tools; other versions come back at first use
```

## A connection is refused

A refused TCP connection ends at once with "connection refused" or "could not connect".

1. Is it the rules? Each refusal is in the kernel log, at most a few per minute:

   ```sh
   sudo journalctl -k -g skylab-agent-egress --since -10min   # DST= and DPT= name the target
   sudo nft list table inet skylab_agent                      # the rules, with counters
   ```

2. If names do not resolve, the DNS server may have changed since the last playbook run: compare
   `/etc/resolv.conf` with the rules, and run the playbook again.
3. If an agent really needs a private address, add an exception. Each one opens a single port of a single
   address to every agent, so keep it in `host_vars` and note why:

   ```yaml
   agent_host_egress_allow:
     - { address: 192.0.2.30, protocol: tcp, port: 443 }
   ```

## Services do not start

The agent user's services need the network rules:

```sh
systemctl status skylab-agent-egress.service 'user@1100.service'
sudo nft -c -f /etc/skylab/agent-egress.nft     # says what is wrong with the rule file
```

A playbook run repairs the file and starts both again. Stopping `skylab-agent-egress.service` stops the
agent user's services; `sudo systemctl start user@1100.service` starts both. An SSH login as the agent user
still works while the rules are missing, **without any network restriction**: use it for repairs only.

## Limits

`agent_host_memory_max`, `agent_host_swap_max` and `agent_host_tasks_max` apply to everything the account runs
together. What it uses now, and how often a process was stopped (`oom_kill`):

```sh
systemctl status user-1100.slice
cat /sys/fs/cgroup/user.slice/user-1100.slice/memory.events
```

## SSH changes and lock-outs

This applies to every Skylab host. Only the administrator and, on an agent host, the agent user can log in, and
only with a key. When a run changes that, it first starts a timer on the machine, then logs in again, and stops
the timer if that worked. After a failure **wait five minutes**: the previous configuration comes back by
itself. Then correct the inventory and run the playbook again.

To allow passwords again: `base_ssh_disable_password_auth: false` in the host's `host_vars`.

## Updates and reboots

This too applies to every Skylab host. Debian's security updates are installed every morning, nothing else is,
and nothing reboots by itself. The greeting of an SSH login says when a reboot is needed.

```sh
sudo less /var/log/unattended-upgrades/unattended-upgrades.log
```

`base_security_updates: false` turns them off.

## Removing it

Taking the host out of `agent_hosts` changes nothing on the machine: the account stays, inside its rules. To
remove it, take the host out of the group and then, on the machine:

```sh
sudo loginctl disable-linger agent
sudo systemctl stop user-1100.slice      # ends everything in the account and waits for it
sudo rm /etc/ssh/sshd_config.d/20-skylab-agent.conf && sudo sshd -t && sudo systemctl reload ssh
sudo userdel -r agent          # deletes the home with everything in ~/src
sudo systemctl disable --now skylab-agent-egress.service
sudo rm -r /etc/systemd/system/skylab-agent-egress.service /etc/systemd/system/user@1100.service.d \
           /etc/systemd/system/user-1100.slice.d /etc/skylab/agent-egress.nft /etc/skylab/agent-authorized-keys \
           /etc/skylab/aqua /usr/local/bin/aqua /usr/local/lib/skylab
sudo systemctl daemon-reload
```

Then the packages, if nothing else on the machine uses them:

```sh
sudo systemctl unmask podman.socket podman.service netavark-dhcp-proxy.socket netavark-dhcp-proxy.service \
                      netavark-firewalld-reload.service
sudo apt-get purge podman docker-cli netavark aardvark-dns passt crun
```
