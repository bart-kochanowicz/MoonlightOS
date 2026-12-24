# Tasks

## 1. Agents' programs and identity [LOCAL]

- [x] 1.1 Add Claude Code, Codex and OpenCode 2 to `ansible/roles/agent_host/files/aqua.yaml` with checksums, and turn off their own updaters in the account's environment. Verify with `ansible/tests/test-agent-tools.py`
- [x] 1.2 Add name and e-mail of author and committer as variables of `agent_host` (empty by default) and a Git configuration of the account that refuses to commit without them. Verify with a render test for both cases, and that an incomplete set fails the validation

## 2. Role `t3code` [LOCAL]

- [x] 2.1 Create the role with version and checksum in its defaults, the verified download, the policy, `service.env` and the service installation as in `design.md`, decision 5; add it to `site.yml` after `agent_host`. Verify with `ansible-lint` and the syntax check
- [x] 2.2 Policy: T3 Connect, telemetry and automatic updates of the agents' programs off; checked before it is written; a change prints the restart command and restarts nothing
- [x] 2.3 Tests: the service listens on loopback, the version has a checksum, the policy holds the three settings, and only `agent_hosts` get the role (`test-profiles.py`)

## 3. Rehearsal on a disposable machine [LOCAL]

- [x] 3.1 Apply to a clean Debian 13 machine. Verify that the second run reports `changed=0`, that T3 Code answers on loopback and through a port forward and not at the machine's address, and that the agents' programs start from the service. Done 2026-12-24 on arm64: second run `ok=66 changed=0 failed=0`
- [x] 3.2 Install the previous version, update it, run the playbook again. Verify that the version stays and nothing restarts. Done 2026-12-24 from 0.1.16 to 0.1.17: the run changed only the policy, said that a restart is needed, and the next one reported `changed=0`
- [x] 3.3 Go back to the previous version with the saved data, following the documentation. Verify that a thread created before the update is there. Done 2026-12-24. Version 0.1.16 does not know the setting `autoUpdateProviders`, so the policy for the rehearsal left it out; the documentation names this case
- [x] 3.4 Follow the removal steps. Verify that nothing of T3 Code runs, and that the playbook installs it again. Done 2026-12-24

## 4. Documentation and checks [LOCAL]

- [x] 4.1 Write `docs/t3code.md`: the GitHub account, the sign-ins and how to revoke them, connecting the laptop, adding a repository, updating and going back, removal
- [x] 4.2 Update `docs/agent-host.md`, `docs/architecture.md`, `docs/implementation-plan.md` (AC-SKY-T3-*, new AC-SKY-AGENT-GITHUB) and `README.md`
- [x] 4.3 Update S4 in `docs/roadmap.md`: the decision on the GitHub account, S2 no longer a dependency, and AC-SKY-T3-UPDATE, since going back needs the saved data
- [x] 4.4 Run `scripts/validate.sh`. Verify `All local checks passed.`

## 5. On the client, over the VPN [HW]

- [x] 5.1 Dry run with `--diff`, then `--tags agent_host,t3code`, then a full run. Verify `changed=0 failed=0` on the last (AC-ANSIBLE-IDEMPOTENT) and that the kiosk did not restart. Done 2026-12-24 from `main` at `6628bef`: dry run `ok=164 changed=8 failed=0`, `--tags agent_host,t3code` `ok=58 changed=16 failed=0`, full run `ok=168 changed=0 failed=0`; kiosk and console kept their start time and restart count. T3 Code answers through a port forward and not at the machine's address, and Git refuses to commit without the names
- [ ] 5.2 With the owner: create the agents' GitHub account, set the identity in the private inventory, sign in to GitHub, Claude and Codex
- [ ] 5.3 Clone both repositories with forks. Verify that a push to and a merge in the owner's repositories are refused, and that no credential of the owner's account is in the account (AC-SKY-AGENT-GITHUB)
- [ ] 5.4 From the laptop, over the VPN: connect with the desktop app, take a small task to a pull request, and merge it as the owner, once in each repository. Verify author, committer, base branch and fork (AC-SKY-T3-REMOTE), also of the commits on `main` after the merge; document which way of merging keeps them
- [ ] 5.5 Start a long task and disconnect the laptop. Verify that it ends and its result is there (part of AC-SKY-T3-PERSIST)
- [ ] 5.6 Record the memory of T3 Code idle and with one and two agents, for S5
- [ ] 5.7 At the next release of T3 Code: save the data, update, verify threads and settings, and that the playbook reports `changed=0` (AC-SKY-T3-UPDATE)

## 6. With somebody at home [HW]

- [ ] 6.1 Reboot while a thread runs. Verify that T3 Code answers before anyone logs in, that its port is closed from a device at home, and record what happened to the thread (AC-SKY-T3-BOOT, AC-SKY-T3-REBOOT)
- [ ] 6.2 Keep a task running through a gaming session, the TV going off, and `moonlightos-maintenance on` and `off` (AC-SKY-T3-PERSIST)
