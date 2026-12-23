# Tasks

Only phase S1. Later phases get their own changes (`docs/roadmap.md`). Nothing under `ansible/`,
`packaging/` or `scripts/` is edited in this change.

## 1. Architecture and roadmap [LOCAL]

- [x] 1.1 Write `docs/architecture.md` from `design.md`: system context, subsystems and their roles, the two lifecycles (marked as planned for S2), ownership split with the homelab repository, the naming table (D10), and the integration contracts. Verify that each contract names its owners, format, inputs and failure behaviour, that the section on layer 2 dependencies lists the TV's magic packet, and that every Mermaid diagram renders in GitHub's preview
- [x] 1.2 Move this change's `roadmap.md` to `docs/roadmap.md`, fix its links and its introduction, and point `proposal.md`, `design.md` and `tasks.md` to the new place. Verify that no relative link in `docs/` or in this change is broken
- [x] 1.3 In `docs/implementation-plan.md`, say in the introduction that it covers the MoonlightOS gaming subsystem and link the roadmap, and add AC-REPO-4 to the phase 0 table ("a change of names or documents leaves `ansible/`, `packaging/` and `scripts/` unchanged; the next playbook run reports `changed=0`"). Verify that no existing criterion or recorded result changed (`git diff` shows additions and the introduction only)

## 2. Repository identity [LOCAL]

- [x] 2.1 Rework the start of `README.md`: Skylab and its purpose first, then MoonlightOS as the gaming subsystem with its logo and its existing guide. Add the new documents to the layout, and mark always-on operation and AI agents as planned, with a link to the roadmap. Verify that every command, setting and table of the gaming guide is still there and that no planned capability reads as available
- [x] 2.2 Update `AGENTS.md`: what the project is, the two new documents under "Where things are", and one rule that gaming identifiers keep their MoonlightOS names (link to the naming table). Verify that it stays at about one page and that `scripts/validate.sh` passes its agent setup check
- [x] 2.3 Update `context` in `openspec/config.yaml` for the platform, and let the proposal rule accept a phase from `docs/roadmap.md` as well as from `docs/implementation-plan.md`. Verify with `openspec validate --all --strict` and by reading the output of `openspec instructions proposal --change evolve-moonlightos-into-skylab --json`
- [x] 2.4 Search the tracked files for `MoonlightOS` outside the archive, and check each hit in a document against the naming table. Record in the pull request which were changed and that all others are gaming identity or compatibility names

## 3. Integration [LOCAL]

- [x] 3.1 Verify AC-REPO-4: `git diff --stat origin/main -- ansible packaging scripts openspec/changes/archive` prints nothing
- [x] 3.2 Run `openspec validate evolve-moonlightos-into-skylab --strict`, `openspec validate --all --strict` and `scripts/validate.sh`; verify that the script ends with `All local checks passed.` and list the skipped checks in the pull request

## 4. Repository rename, by the owner after the merge [LOCAL]

- [x] 4.1 Before: no pull request is open that someone is working on, the name `skylab` is free in the account, and `main` is green
- [x] 4.2 Rename the repository to `skylab` in GitHub's settings and set the description to "Always-on personal computing hub for game streaming, AI agents and remote development." Verify that the old web address redirects and that issues, pull requests and the `protect-main` ruleset are there
- [x] 4.3 Update the remote in each local clone with `git remote set-url origin <new URL>` (worktrees share it). Verify with `git fetch` and `gh repo view`. Leave the local directory name as it is
- [x] 4.4 Open a small pull request in the renamed repository; verify that the `validate` check runs, that the ruleset still requires it, and that T3 Code shows the pull request
- [x] 4.5 If something fails, rename the repository back; GitHub then redirects the new name. Never create another repository called `MoonlightOS`, because that ends the redirect. Verify that the steps taken, or "no rollback needed", are recorded here

Record, 2026-12-23: an agent renamed the repository at the owner's request, right after the merge of
#42. The old web, pull request and Git addresses redirect, all 42 pull requests are there (the repository
has no issues), and `protect-main` is active. #43 is the first pull request after the rename: `validate`
runs, the ruleset blocks the merge until it is green, and T3 Code shows it. No rollback needed.

## 5. Hardware [HW]

- [x] 5.1 After the merge, with a client that was up to date before it, run the playbook once with the unchanged private inventory. Verify `changed=0 failed=0` and that `NRestarts` and `ActiveEnterTimestamp` of the kiosk are the same as before (AC-REPO-4)
- [x] 5.2 Run it a second time and verify `changed=0` (AC-ANSIBLE-IDEMPOTENT)

Record, 2026-12-23: a dry run and then two full runs each reported `ok=109 changed=0 failed=0` (`ok=107`
in the dry run), and `NRestarts` and `ActiveEnterTimestamp` of the kiosk and the console did not change.
The runs used commit `88897bb` of the branch `keep-client-awake`, not `main`: that change had been
applied to the client earlier the same day, and `main` would have undone part of it. The commit contains
this change (#42) and differs from `main` under `ansible/` only by `power_always_on`.

## Workflow follow-up

- Archive this change after groups 4 and 5 are recorded.
- Then propose S2 (always-on mode) as the next change, after `trial-drm-renderer` is decided and
  `start-kiosk-without-network` is archived.
