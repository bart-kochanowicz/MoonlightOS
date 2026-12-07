# Tasks

## 1. Ansible configuration [LOCAL]

- [x] 1.1 Set `force_handlers = true` in the `[defaults]` section of `ansible/ansible.cfg` with a comment explaining why, and verify `ansible-config dump --only-changed` in `ansible/` shows `DEFAULT_FORCE_HANDLERS(...) = True`
- [x] 1.2 Run `openspec validate run-handlers-after-failed-runs --strict` and `scripts/validate.sh`, and verify it ends with `All local checks passed.`

## 2. Hardware [HW]

- [x] 2.1 On the M720q, if the first playbook run fails after the base role, verify `journalctl -u ssh` shows a reload during that run; otherwise remove `/etc/ssh/sshd_config.d/10-moonlightos.conf`, run the playbook with an empty `moonlight_deb_sha256`, and verify the same. Verified 2026-12-07 on a fresh client: the first run with an empty `moonlight_deb_sha256` failed in the moonlight role, `Restart journald`, `Reload sysctl` and `Reload sshd` still ran, and `journalctl -u ssh` shows `Received SIGHUP; restarting` during that run

## Workflow follow-up

- Archive after the [HW] task is done.
