# Tasks

One pull request for groups 1 to 4. Every step on the client starts with a dry run and needs the owner's approval.

## 1. Tools in the role `agent_host` [LOCAL]

- [ ] 1.1 Add `tasks/toolchain.yml` with the Debian packages (decisions 1 and 3) as a list in the role defaults. Verify in the render test that neither `docker.io` nor `podman-docker` is in the list
- [ ] 1.2 Install `aqua` at a pinned version with its checksum, and its configuration and checksum file in `/etc/skylab/aqua/`, owned by root, with checksums required (decision 2). Install the default set as the agent user. Verify in the rehearsal that a second run reports `changed=0`
- [ ] 1.3 Add an offline test, called by `scripts/validate.sh`: every package in the configuration has an exact version and a checksum for x86-64, and checksums are required. Verify that it fails when a version is raised without its checksum
- [ ] 1.4 Install OpenSpec with `npm` at an exact version, without install scripts, only when the installed version differs. Verify in the test of 1.3 that the version is the one in `.github/workflows/validate.yml`
- [ ] 1.5 Add the environment file and the line in `~/.bashrc` (decision 4). Verify that the rest of `~/.bashrc` is kept

## 2. Containers [LOCAL]

- [ ] 2.1 Mask Podman's socket and service for root, and enable the agent user's socket. Verify in the rehearsal that only the agent user's socket exists
- [ ] 2.2 Extend the removal steps for images, tools and packages. Verify them in the rehearsal

## 3. Rehearsal on a disposable machine [LOCAL, not part of `scripts/validate.sh`]

- [ ] 3.1 Apply the role to a new Debian 13 machine in OrbStack (arm64, see Risks) twice; verify `failed=0`, then `changed=0`
- [ ] 3.2 Repeat the table of cases in `design.md`. Verify that every result is the same
- [ ] 3.3 Compare the tools in a login shell, a command over SSH and a user service. Verify that they are the same, and that the administrator's environment did not change
- [ ] 3.4 Change a recorded checksum. Verify that the run fails

## 4. Documentation and integration [LOCAL]

- [ ] 4.1 Extend `docs/agent-host.md`: the tools, a repository's own versions, containers, raising a version, cleaning up. Verify every command on the rehearsal machine
- [ ] 4.2 Add AC-SKY-TOOLCHAIN to `docs/implementation-plan.md`. Update `docs/roadmap.md` (S3 scope as built; the finding of decision 5 under S4), `docs/architecture.md` and `README.md`. Verify that nothing of S4 reads as available
- [ ] 4.3 Ask the homelab repository for the change in its log tests, as an issue there. Verify that it says what fails and why
- [ ] 4.4 Run `openspec validate add-agent-toolchain --strict` and `scripts/validate.sh`; verify that the script ends with `All local checks passed.` and list skipped checks in the pull request

## 5. On the client, over the VPN [HW]

- [ ] 5.1 Dry run with `--diff`, then `--tags agent_host`, then a full run. Verify `changed=0 failed=0` on the last (AC-ANSIBLE-IDEMPOTENT) and that the kiosk did not restart
- [ ] 5.2 From a container on the default, a named and the machine's network: GitHub and a package registry answer; the router, Home Assistant, the gaming PC and an IPv6 neighbour are refused (AC-SKY-EGRESS). Verify that no container socket of root exists (AC-SKY-AGENT-USER)
- [ ] 5.3 Clone both repositories as the agent user and run their checks (AC-SKY-TOOLCHAIN). Record the time and the peak memory, which S4 and S5 need
