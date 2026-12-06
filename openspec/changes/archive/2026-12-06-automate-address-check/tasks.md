# Tasks

No Ansible role changes, so there is no playbook idempotency run, and no [HW] task group.

## 1. Address check [LOCAL]

- [x] 1.1 Add an address check step to `scripts/validate.sh` (git grep over tracked and untracked, non-ignored files; allow 192.0.2.0/24, 198.51.100.0/24, 127.0.0.0/8, 0.0.0.0) and verify it passes on the current tree
- [x] 1.2 Verify the failure path: add a scratch file containing a private (RFC 1918) address, confirm `scripts/validate.sh` names the file and line and exits 1, then delete the file
- [x] 1.3 Verify the ignore path: put a real-looking address in a git-ignored `ansible/inventory/hosts.yml`, confirm the address check passes, then delete the file
- [x] 1.4 Point AC-REPO-2 in `docs/implementation-plan.md` and the "Local validation" list in `README.md` at the new check, and verify both read correctly

## 2. Integration [LOCAL]

- [x] 2.1 Run `openspec validate automate-address-check --strict` and `scripts/validate.sh`, and verify the script ends with `All local checks passed.`

## Workflow follow-up

- Archive the change so `openspec/specs/repository-validation/spec.md` picks up the modified requirements.
