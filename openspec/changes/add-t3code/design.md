# Design

## Context

- The agent account exists with network rules, limits, lingering and pinned tools (`add-agent-host`,
  `add-agent-toolchain`). D6 and D7 of the archived change `evolve-moonlightos-into-skylab` set the direction: one
  account, T3 Code through its own service on loopback.
- `main` of both repositories requires a pull request and the check `validate`, but no approval. In the homelab this also
  applies to administrators. A merge there reaches the cluster.
- Both repositories are public. Their checks for pull requests use no secrets.
- T3 Code v0.1.17 was tried on 2026-12-24 on a disposable arm64 machine with the roles applied. Facts marked
  *(tried)* come from there. Nothing of this is on the client.

## Goals / Non-Goals

**Goals:** start work from the laptop and let it run without the laptop; tell the agents' work from the owner's; leave
merging to the owner even when an agent misbehaves.

**Non-Goals:** protecting agents from each other; access without SSH; tuning for the stream.

## Decisions

### 1. Agents work from forks, without rights in the owner's repositories

The agents' account is an ordinary GitHub account. It is **not** a collaborator. It pushes to its own forks and opens pull
requests from them, as any outside contributor does.

- It cannot merge or push, because it has no write access. No branch rule has to be right for this to hold.
- A workflow changed in a fork's pull request runs without the repository's secrets.
- No setting of the owner's repositories changes, and the owner's own pull requests work as before.
- GitHub's terms allow one free machine account besides a personal one. A person creates it and answers for it.

What it costs:

- The first run of the checks in each repository waits for the owner's approval, until one pull request of the account
  has been merged.
- Agents cannot set labels, start a failed check again, or stack pull requests on each other.
- A private repository would need another solution.

Rejected:

- *Collaborator, one required approval, bypass for the owner.* This was the recommendation in `add-agent-toolchain`,
  decision 5. It needs new rules in both repositories; in the homelab today's rule would block the owner as well, since
  nobody can approve their own pull request. A collaborator can also push a branch whose workflow reads the
  repository's secrets.
- *The owner's account with a restricted token.* Ruled out by the owner. GitHub could not tell the two apart.
- *A GitHub App.* Its tokens last one hour, so a private key and a service to renew them would have to be on the machine.

### 2. `origin` is the owner's repository, `fork` receives the pushes

```
git clone https://github.com/<owner>/<repository> ~/src/<repository>
gh repo fork --remote --remote-name fork
git config remote.pushDefault fork
gh repo set-default <owner>/<repository>
```

T3 Code starts new worktrees from `origin` *(its default setting)*, and it reads `remote.pushDefault` when it pushes
*(its source at the tag)*. With GitHub's usual names, `origin` for the fork, new work would start from a fork that falls
behind. Whether T3 Code's own button for pull requests handles this is checked [HW]; `gh pr create` is the fallback.

### 3. The owner is the author, the agents' account is the committer

What a push may do depends on the login, not on the names in a commit. So the two are set separately:

| | Account |
| --- | --- |
| Sign-in, push, pull request | agents |
| Committer of a commit | agents |
| Author of a commit | owner |

The owner is responsible for what is merged and stays the author in the history, as today. The committer, the pull
request and the agent's `Co-Authored-By` line show who made the commit. Git has separate settings for author and
committer, and a rebase keeps them *(tried)*. The addresses are GitHub's `noreply` ones, because both repositories are
public.

- **The way of merging matters.** *Create a merge commit* and *Rebase and merge* should keep the author. *Squash and
  merge*, which the homelab uses today, makes a new commit, and GitHub's documentation does not say who becomes its
  author. The homelab requires a linear history, so *Rebase and merge* is the alternative there. The first pull request
  in each repository shows the result [HW].
- Rejected: the agents' account as author and the owner in a `Co-authored-by` line. It depends on every agent writing
  the line every time.

### 4. One sign-in for GitHub, over HTTPS

`gh auth login` with a code that is entered on the laptop, then `gh auth setup-git`. One credential serves Git and the
API and is revoked in one place. The token has wide scopes, but the account owns nothing except forks. A fine-grained
token does not help: it reaches only repositories of its own account, so it could not open the pull request.

- Rejected: an additional SSH key. A second credential with no gain.

### 5. T3 Code by its own service, first installation by Ansible

The new role `t3code` runs after `agent_host`, which it needs.

1. Download the release archive, compare it with the checksum in the role's defaults, unpack it to
   `~/.t3/runtime/versions/<version>`, where T3 Code looks for it, and run its `install`.
2. Write the policy after `t3 policy check` accepts it, and `~/.t3/service.env`.
3. Run `t3 service install`.

All of it happens only while the unit `t3code.service` of the agent user is missing; the policy and the address are always
kept in place.
*(Tried:* the service answers within seconds, comes back with the user manager, gets the tools and the container engine
from the account's environment, and answers through a port forward but not at the machine's address.*)*

- The official `install.sh` is not used, because it takes the checksum from the same place as the archive.
- `t3 service protect` is not run. It writes system units with `sudo`; that is S5.
- T3 Code updates itself afterwards, from the laptop or with `t3 update`. The laptop's app and the server have to
  match, and T3 Code owns the database that an update changes.

### 6. A policy that agents cannot change

T3 Code reads `/etc/t3code/policy.json`, which only root can write. It turns off T3 Connect, telemetry, and the automatic
update of the agents' programs, which are pinned (decision 8).

- *(Tried:* a policy that allows only clients on the machine also refuses the pairing codes needed over SSH. So that
  limit is not set; the loopback address and the network rules keep other devices out.*)*
- T3 Code does not start with an invalid policy. So the file is checked before it is written.
- A changed policy needs a restart, which interrupts agents. The role prints the command and leaves the moment to the
  operator.

### 7. Connecting from the laptop

The desktop app has a connection type SSH: it logs in as the agent user, finds the running service, and forwards the
port itself. A manual `ssh -L` with a browser is the documented alternative. Both use the key that is in the inventory.

### 8. Claude Code, Codex and OpenCode through `aqua`

All three are in `aqua`'s registry, so they get the same pins, checksums and script as the other tools. Their own
updaters are turned off. OpenCode is version 2; T3 Code supports version 1 only in part.

- A new model may need a newer program: then the version is raised by a pull request here.
- The button **Update now** in T3 Code would install a second copy beside the pinned one. The documentation says not to
  use it for these three.
- Rejected: letting them update themselves. It saves small pull requests, but programs that hold the logins would then
  change without a check.

### 9. Permission mode

T3 Code's default is full access: agents do not ask before each command. That stays. The account, the network rules and
the missing rights on GitHub are the boundary, and tasks that wait for a click do not run while the laptop sleeps.
The operator can choose a stricter mode for each thread.

## Risks / Trade-offs

- **An agent can read the logins of all agents in its account**, and use them on the Internet. → Accepted in D6. The
  GitHub login reaches only forks. Claude and Codex logins can be revoked at the provider; the documentation says where.
- **Text from outside, such as an issue, tells an agent to do something harmful.** → It cannot merge, reach the home
  network or gain root rights. The owner reads the pull request before merging, above all in the homelab.
- **Going back to an older T3 Code.** *(Tried:* from 0.1.17 to 0.1.16 it refuses, because the newer version changed the
  database.*)* → Copy `~/.t3/userdata` with the service stopped before an update; going back means the old version
  with that copy. An update that fails restores the database by itself, says upstream.
- **8 GB for everything.** → T3 Code takes about 0.2 GB idle. How many agents fit is measured on the client; until S5
  the limit of the account protects the console from running out of memory, not from a busy CPU.
- **The agents' account is blocked by GitHub.** → Work stops, nothing of the owner's is lost. The forks are copies.

## Migration Plan

1. Merge, dry run, `--tags agent_host,t3code`, full run with `changed=0`. The kiosk is not restarted.
2. The owner creates the account, puts name and e-mail into the private inventory, and signs in.
3. Clone both repositories again as in decision 2, and take one small task to a merged pull request.
4. Checks that need a reboot, a game or the TV wait until somebody is at home.

Rollback: `t3 uninstall` keeps the data; deleting `~/.t3` removes it. Revoke the logins at GitHub, Anthropic and OpenAI.

## Open Questions

- **Agents on the laptop.** They commit from the owner's account today, this change included. The same account and forks
  can be used there, as a second login that T3 Code selects for each project, again with the owner as author. Proposed: decide
  after the first weeks with Skylab, because the work is meant to move there.
- **OpenCode** needs a model provider of its own. It is installed, and signed in only if the owner wants it.
