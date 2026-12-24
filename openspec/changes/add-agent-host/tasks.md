# Tasks

Two pull requests: group 1, then groups 2 to 5. Nobody is at the machine, so every step on the client is done
over the VPN, starts with a dry run and needs the owner's approval.

## 1. Capability groups, first pull request [LOCAL]

- [x] 1.1 Split `ansible/site.yml` into the base play for both groups and the gaming play (decision 1; the third play comes with its role in 3.1), and mention `agent_hosts` in a comment in `hosts.example.yml`. Verify with `--list-tasks` that the tasks and their order for a host in `moonlight_clients` are the same as before the split
- [x] 1.2 Add an offline test, called by `scripts/validate.sh`, that lists hosts and tasks for a gaming-only, an agents-only and a combined inventory. Verify that it fails when a gaming role is added to the wrong play
- [x] 1.3 Add AC-SKY-GROUPS, AC-SKY-PROFILE, AC-SKY-AGENT-USER, AC-SKY-EGRESS and AC-SKY-SSH-KEYS to `docs/implementation-plan.md`, marked [LOCAL] or [HW]. Verify that each ID in this change's specs is there
- [x] 1.4 Run `scripts/validate.sh`; verify that it ends with `All local checks passed.`

## 2. SSH and security updates in `base` [LOCAL]

- [x] 2.1 Replace `DenyUsers` with an `AllowUsers` list that defaults to the administrator, and set `base_ssh_disable_password_auth: true` in a new `group_vars/all.yml`. Verify in the render test: list present, passwords off, no kiosk variable read by `base`
- [x] 2.2 Fail before any change when the administrator is not on the list, or has no authorised key while passwords are off. Verify with a test for each refusal
- [x] 2.3 Apply SSH changes with the timer, the new login and the cancel step (decision 3). Verify in the rehearsal (group 4), and that a run without a change starts no timer
- [x] 2.4 Add `unattended-upgrades` for security updates only, without reboots, with an on/off setting, and the login message about a needed reboot. Verify in the rehearsal with `apt-config dump` and `unattended-upgrade --dry-run --debug`

## 3. Role `agent_host` [LOCAL]

- [x] 3.1 Create the role and its play with its account, workspace, authorised keys, `AllowUsers` drop-in and lingering (decision 7), and `group_vars/agent_hosts.yml`. Verify in the render test that the account has no supplementary group and that a user ID already in use is refused
- [x] 3.2 Add the nftables table, its unit and the drop-in that ties the user manager to it (decisions 4 and 5). Verify the rendered rules in the render test: both user ID ranges, DNS servers, exceptions, all IPv6, no "established" rule
- [x] 3.3 Add the slice limits (decision 6). Verify the rendered drop-in
- [x] 3.4 Let the address check in `scripts/validate.sh` accept whole reserved blocks only (decision 9). Verify with a test that a private host address, a smaller subnet and a block without its prefix still fail

## 4. Rehearsal on a disposable machine [LOCAL, not part of `scripts/validate.sh`]

- [x] 4.1 Create a new Debian 13 x86-64 machine in OrbStack, reached over SSH like the client. Run the playbook with an agents-only inventory twice; verify `failed=0`, then `changed=0` (AC-SKY-PROFILE). Done 2026-12-24 on a new machine: `ok=59 changed=35 failed=0`, then `ok=42 changed=0 failed=0`. Also from the configuration of `main` before this change, with a dry run first
- [x] 4.2 Force a lock-out with a wrong user list and the pre-check bypassed. Verify that the run fails, that the old configuration is back within 5 minutes, and that the next correct run succeeds. Done 2026-12-24: the run failed, the administrator was refused, and was back 5 minutes after the change
- [x] 4.3 Cut the connection between the change and the new login. Verify that the old configuration returns. Done 2026-12-24, by killing Ansible right after the reload. A run repeated while the timer waits keeps its change and stops the timer
- [x] 4.4 Repeat the table of cases in `design.md` against the role's rules. Verify that every result is the same. Done 2026-12-24, also over IPv6 and with an exception. The container case was tested by its subordinate user ID, without a container. The log entry of a refusal could not be seen: OrbStack's machines share a kernel and do not get its log; it is part of 6.4
- [x] 4.5 Reboot the machine. Verify that the rules are loaded before the agent's user manager starts, and that a broken rule file keeps the user manager down while SSH for the administrator works. Done 2026-12-24. The rehearsal showed that a repaired rule file did not bring the user manager back; the role now starts it
- [x] 4.6 Allocate memory as the agent user beyond the limit. Verify that the process is stopped and the administrator can log in. Done 2026-12-24 with a limit of 500 MB. The first design, with `MemoryHigh` below the maximum, failed this test (decision 6)

## 5. Documentation and integration [LOCAL]

- [x] 5.1 Write `docs/agent-host.md`: entering the account, the workspace, finding refused connections, adding an exception, limits, updates and reboots, removal. Verify every command in it on the rehearsal machine
- [x] 5.2 Update `docs/roadmap.md` (S3 in two changes, and how the repositories send each other requests), `docs/architecture.md` (agent host and `base` as built, no more `DenyUsers`), `README.md` and the example inventory. Verify that nothing of S4 reads as available
- [x] 5.3 Run `openspec validate add-agent-host --strict` and `scripts/validate.sh`; verify that the script ends with `All local checks passed.` and list skipped checks in the pull request

## 6. On the client, over the VPN [HW]

- [x] 6.1 After the first pull request: dry run and full run from `main` with the unchanged inventory. Verify `changed=0` and that the kiosk did not restart (AC-SKY-GROUPS). Done 2026-12-24 from `main` at `b81f038`: dry run `ok=108 changed=0 failed=0`, full run `ok=110 changed=0 failed=0`, kiosk and console with the same start time and restart count as before
- [x] 6.2 After the second: dry run with `--diff`, then `--tags base`. Verify that a new login with a key works, that a password, root and the kiosk user are refused (AC-SKY-SSH-KEYS), and that no rollback timer is left. Done 2026-12-24 from `main` at `f8887f8`: `ok=25 changed=8 failed=0`; the kiosk did not restart
- [x] 6.3 Add the host to `agent_hosts`, dry run, then `--tags agent_host`. Verify that the kiosk did not restart, and that the stream, waking the TV and the Home Assistant event still work or show no new error in the journal. Done 2026-12-24: `ok=35 changed=21 failed=0`; kiosk and console kept their start time and restart count, no error in the journal. Nobody was playing, so the stream, the TV and the event were not exercised
- [x] 6.4 As the agent user: `sudo`, the kiosk user's home and the webhook URL are refused (AC-SKY-AGENT-USER); GitHub and a package registry answer; the TV, the gaming PC, Home Assistant, the router and an IPv6 neighbour are refused at once, and the journal names them (AC-SKY-EGRESS). Done 2026-12-24: every refusal took under 60 ms and is in the journal. The TV was off and its address unknown, so another address in its network was used. Without a container, which comes with `add-agent-toolchain`
- [ ] 6.5 Start a server as the agent user on all addresses. Verify that the laptop reaches it through a port forward and not directly. Half done 2026-12-24: the port forward works. The direct connection timed out, but so did one to a server of the administrator: the homelab's firewall drops it first. Repeat from a device on the machine's own network
- [x] 6.6 Run the full playbook again; verify `changed=0 failed=0` (AC-ANSIBLE-IDEMPOTENT). Done 2026-12-24: `ok=144 changed=0 failed=0`
- [ ] 6.7 After two days, verify in the log that automatic updates ran and that nothing outside the security archive was installed

## 7. With someone at home [HW]

- [ ] 7.1 Reboot, together with task 2.5 of `keep-client-awake`. Verify that SSH answers, the rules are loaded, the agent's user manager runs and the console starts as before
