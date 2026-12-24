# Tasks

One pull request for groups 1 to 4. Every step on the client starts with a dry run and needs the owner's approval.

## 1. Tools in the role `agent_host` [LOCAL]

- [x] 1.1 Add `tasks/toolchain.yml` with the Debian packages (decisions 1 and 3) as a list in the role defaults. Verify in the render test that neither `docker.io` nor `podman-docker` is in the list
- [x] 1.2 Install `aqua` at a pinned version with its checksum, and its configuration and checksum file in `/etc/skylab/aqua/`, owned by root, with checksums required (decision 2). Install the default set as the agent user. Verify in the rehearsal that a second run reports `changed=0`
- [x] 1.3 Add an offline test, called by `scripts/validate.sh`: every package in the configuration has an exact version and a checksum for x86-64, and checksums are required. Verify that it fails when a version is raised without its checksum
- [x] 1.4 Install OpenSpec with `npm` at an exact version, without install scripts, only when the installed version differs. Verify in the test of 1.3 that the version is the one in `.github/workflows/validate.yml`. Uses Ansible's npm module, which compares versions itself
- [x] 1.5 Add the environment file and the line in `~/.bashrc` (decision 4). Verify that the rest of `~/.bashrc` is kept

## 2. Containers [LOCAL]

- [x] 2.1 Mask Podman's socket and service for root, and enable the agent user's socket. Verify in the rehearsal that only the agent user's socket exists
- [x] 2.2 Extend the removal steps for images, tools and packages. Verify them in the rehearsal

## 3. Rehearsal on a disposable machine [LOCAL, not part of `scripts/validate.sh`]

- [x] 3.1 Apply the role to a new Debian 13 machine in OrbStack (arm64, see Risks) twice; verify `failed=0`, then `changed=0`. Done 2026-12-24, on a machine in the client's state: dry run `failed=0`, then `ok=39 changed=13 failed=0`, then `ok=38 changed=0 failed=0`
- [x] 3.2 Repeat the table of cases in `design.md`. Verify that every result is the same. Done 2026-12-24: the container cases as in the table. skylab's checks pass with nothing skipped. Of homelab's, only the log tests (4.3) and the Terraform check fail, the latter for lack of an arm64 hash
- [x] 3.3 Compare the tools in a login shell, a command over SSH and a user service. Verify that they are the same, and that the administrator's environment did not change
- [x] 3.4 Change a recorded checksum. Verify that the run fails. Done 2026-12-24: the run stopped at that tool and the next correct run repaired it

## 4. Documentation and integration [LOCAL]

- [x] 4.1 Extend `docs/agent-host.md`: the tools, a repository's own versions, containers, raising a version, cleaning up. Verify every command on the rehearsal machine
- [x] 4.2 Add AC-SKY-TOOLCHAIN to `docs/implementation-plan.md`. Update `docs/roadmap.md` (S3 scope as built; the finding of decision 5 under S4), `docs/architecture.md` and `README.md`. Verify that nothing of S4 reads as available
- [x] 4.3 Ask the homelab repository for the change in its log tests, as an issue there. Verify that it says what fails and why. Done 2026-12-24: homelab issue #291
- [x] 4.4 Run `openspec validate add-agent-toolchain --strict` and `scripts/validate.sh`; verify that the script ends with `All local checks passed.` and list skipped checks in the pull request

## 5. On the client, over the VPN [HW]

- [x] 5.1 Dry run with `--diff`, then `--tags agent_host`, then a full run. Verify `changed=0 failed=0` on the last (AC-ANSIBLE-IDEMPOTENT) and that the kiosk did not restart. Done 2026-12-24 from `main` at `a9d3f43`: dry run `ok=149 changed=6 failed=0`, `--tags agent_host` `ok=40 changed=13 failed=0`, full run `ok=157 changed=0 failed=0`; kiosk and console kept their start time and restart count
- [x] 5.2 From a container on the default, a named and the machine's network: GitHub and a package registry answer; the router, Home Assistant, the gaming PC and an IPv6 neighbour are refused (AC-SKY-EGRESS). Verify that no container socket of root exists (AC-SKY-AGENT-USER). Done 2026-12-24: every refusal was immediate, and the journal names every target; on the machine's network a container running as another user is refused too. The TV was off and its address unknown, so another address in its network was used. The IPv6 neighbour, which has a link-local address, was tried from the default and the machine's network. From a named network with IPv6, addresses in the machine's own IPv6 network were tried instead: refused at once, while GitHub answered. The system units of Podman are masked and inactive, and there is no `/run/docker.sock`
- [ ] 5.3 Clone both repositories as the agent user and run their checks (AC-SKY-TOOLCHAIN). Record the time and the peak memory, which S4 and S5 need. Run 2026-12-24 without `sudo` or credentials. This repository: `All local checks passed.` in 276 s. The homelab at `b556754`: 11 s for `aqua install`, then 304 s for `make -k validate`, using its own `uv` version; everything passes except five log test classes, which fail when they delete their temporary directory (`bart-kochanowicz/homelab#291`). Peak memory of the agent slice 5.2 GiB of 5.7 GiB allowed, which includes the file cache (4.4 GiB of it right after the run), 0.3 MiB of swap, no process killed. Still to do: repeat the homelab checks once the issue is fixed
