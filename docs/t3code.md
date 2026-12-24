# T3 Code and the agents

[T3 Code](https://github.com/pingdotgg/t3code) runs AI agents on Skylab and shows them on the laptop. An agent goes
on when the laptop sleeps. It runs in the [agent account](agent-host.md), inside its network rules and limits. This page
is for the person who operates it.

| | |
| --- | --- |
| Service | `t3code.service` of the agent user; starts at boot |
| Address | `127.0.0.1:3773` on the machine, so only through SSH |
| Agents | Claude Code, Codex and OpenCode, at the versions of this repository |
| Data | `~/.t3/userdata` (threads, settings), `~/.t3/worktrees` |
| Policy | `/etc/t3code/policy.json`: no T3 Connect, no usage data, no automatic update of the agents. Agents cannot change it |

Agents work with full access: they do not ask before a command. The account is the boundary. For a stricter mode, choose
it in the thread.

## Setting it up

The playbook installs T3 Code on every host in `agent_hosts`. The rest needs a person, once.

### 1. A GitHub account for the agents

Agents have an account of their own **without access to the owner's repositories**. They work in forks and open pull
requests; GitHub refuses a push or a merge by them.

1. Create the account in a private browser window, with an e-mail address of its own and two-factor
   authentication. GitHub allows one free account of this kind for each person.
2. In its settings under **Emails**, keep the address private and copy the `noreply` address. Do the same in the
   owner's account.
3. Put the names into `ansible/inventory/host_vars/<host>.yml`, which Git ignores, and run the playbook with
   `--tags agent_host`:

   ```yaml
   agent_host_git_author: { name: Example Owner, email: owner@example.org }
   agent_host_git_committer: { name: example-agents, email: agents@example.org }
   ```

   The owner is the author of the commits, the agents' account the committer. Without these names Git refuses to
   commit.

**Do not** add the account as a collaborator, and do not sign in as the owner on the machine.

### 2. Sign-ins

Log in with `ssh agent@<address>`. Each command shows a link or a code for a browser on the laptop.

| | Command | Sign out everywhere |
| --- | --- | --- |
| GitHub | `gh auth login --hostname github.com --git-protocol https --scopes workflow --web`, then `gh auth setup-git`. In the browser, be signed in **as the agents' account** | the agents' account → Settings → Applications |
| Claude Code | `claude auth login` | claude.ai → Settings |
| Codex | `codex login --device-auth` | ChatGPT → Settings → Security |
| OpenCode, if wanted | `opencode auth login` | at the provider |

`gh api user --jq .login` must print the agents' account.

### 3. Repositories

```bash
owner=<owner> repository=<repository>
git clone "https://github.com/$owner/$repository" ~/src/"$repository" && cd ~/src/"$repository"
gh repo fork --remote --remote-name fork
git config remote.pushDefault fork
gh repo set-default "$owner/$repository"
```

`origin` stays the owner's repository, because T3 Code starts new work from it. Pushes go to `fork`.

The first pull request in a repository waits until the owner approves the run of its checks. After one merged pull
request that is no longer needed. Agents cannot set labels or start failed checks again.

### 4. The laptop

In the desktop app: **Settings → Environments → Add environment → SSH**, then `agent@<address>` or an alias from
`~/.ssh/config`. The app finds the running service and forwards the port. Then add the projects in `~/src`.

In a browser instead: run `t3 pair` on the machine, keep `ssh -L 3773:127.0.0.1:3773 agent@<address>` open, and open the
address that `t3 pair` printed. It works for five minutes and is a password: do not paste it anywhere else. If T3 Code
runs on the laptop too, its port is taken; use `-L 3774:…` and change the port in the address.

## Everyday commands

As the agent user:

| You want to… | Command |
| --- | --- |
| See whether it runs, and where the log is | `t3 service status` |
| Restart it, for example after a change of the policy | `t3 service restart` (interrupts running agents) |
| See paired devices, remove one | `t3 auth session list`, `t3 auth session revoke <id>` |
| See the policy it uses | `t3 policy show` |

## Updating

**T3 Code** updates itself: the button in the desktop app, or `t3 update`. The playbook installs the first version only
and leaves a newer one alone. Laptop and machine should have the same version.

Save the data first. Going back is refused once a newer version has changed the database, and then only the copy helps.

```bash
t3 --version                                        # remember it
systemctl --user stop t3code
cp -a ~/.t3/userdata ~/.t3/userdata-before-update
systemctl --user start t3code
t3 update
```

**Going back** loses what happened after the copy:

```bash
version=<the old version>
systemctl --user stop t3code
mv ~/.t3/userdata ~/.t3/userdata-new && cp -a ~/.t3/userdata-before-update ~/.t3/userdata
t3 update "$version" --allow-downgrade --yes
t3 service status
```

If the old version does not start, `t3 service status` names the log. It may not know a setting of the policy; then the
administrator takes that setting out of `/etc/t3code/policy.json` until the next run of the playbook.

Remove the copies when everything works.

**Claude Code, Codex and OpenCode** are pinned like the [other tools](agent-host.md#tools): raise the version there. Do not
use **Update now** in T3 Code for them. It installs a second copy that the pins do not know.

## Removing it

```bash
t3 uninstall          # the service and the program; keeps ~/.t3/userdata and ~/.t3/service.env
rm -r ~/.t3           # the data as well: threads, settings, worktrees with unpushed work
sudo rm -r /etc/t3code /etc/skylab/t3code-policy.json   # as the administrator
```

The next run of the playbook installs it again at the version of this repository, unless the host left `agent_hosts` or the role left `site.yml`. Sign out as
in the table above, and delete the forks if they are no longer needed.
