# Tasks

No role, script or doc changes, so there is no playbook idempotency run and no [HW] task group. The
[HW] requirements recorded here are checked by the phase 1 and phase 2 procedures, not by this change.

## 1. Spec format [LOCAL]

- [x] 1.1 Run `openspec validate document-baseline-specs --strict` and verify it passes with no warnings
- [x] 1.2 Check that every `### Requirement:` in `specs/*/spec.md` carries a [LOCAL] or [HW] tag, and an AC-* or HW-* ID where the implementation plan has one, by running `grep -A3 "### Requirement:" openspec/changes/document-baseline-specs/specs/*/spec.md` and reading the output

## 2. Specs match the code [LOCAL]

- [x] 2.1 Check `client-provisioning` against `ansible/site.yml`, `roles/base/tasks/main.yml`, `roles/hardware/tasks/main.yml` and the maintenance handling in `roles/kiosk/tasks/main.yml` and `handlers/main.yml`; fix the spec wherever it claims more than the code does
- [x] 2.2 Check `client-hardware` against `roles/hardware/defaults/main.yml`, `tasks/main.yml` and `templates/asound.conf.j2`; fix the spec where it differs
- [x] 2.3 Check `moonlight-package` against `scripts/build-moonlight-deb.sh` and `roles/moonlight/`; fix the spec where it differs
- [x] 2.4 Check `kiosk-session` against `roles/kiosk/templates/moonlight-kiosk.service.j2`, `kiosk.env.j2`, `files/kiosk-session` and the kiosk role's validation task; fix the spec where it differs
- [x] 2.5 Check `stream-settings` against `kiosk_moonlight_settings` in `roles/kiosk/defaults/main.yml`, the bitrate in `inventory/group_vars/moonlight_clients.yml`, and the settings task; fix the spec where it differs
- [x] 2.6 Check `remote-maintenance` against `roles/base/templates/*.j2` and `roles/kiosk/files/moonlightos-{maintenance,pair,diag}`; fix the spec where it differs
- [x] 2.7 Check `repository-validation` against `scripts/validate.sh`, `ansible/tests/` and `.github/workflows/validate.yml`, and re-run the AC-REPO-2 `git grep` to verify it finds only RFC 5737 addresses

## 3. Integration [LOCAL]

- [x] 3.1 Run `scripts/validate.sh` and verify it ends with `All local checks passed.`

## Workflow follow-up

- After the proposal and specs are reviewed and the PR is approved, archive the change with
  `openspec-archive-change` so the specs land in `openspec/specs/`, and verify that
  `openspec list --specs` shows the seven capabilities.
- Open separate changes for the findings in design.md, starting with the automated AC-REPO-2 check.
