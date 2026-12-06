# Tasks

## 1. Moonlight role [LOCAL]

- [x] 1.1 Register the copy and install results in `ansible/roles/moonlight/tasks/main.yml`, notify `Reinstall Moonlight package` from the copy task and `Restart kiosk` from the install task, and verify with `ansible-playbook --syntax-check` through `scripts/validate.sh`
- [x] 1.2 Add `ansible/roles/moonlight/handlers/main.yml` with `Reinstall Moonlight package` (runs `apt-get install --reinstall` only when the install task did not change, then notifies `Restart kiosk`), and verify ansible-lint passes with the production profile

## 2. Integration [LOCAL]

- [x] 2.1 Run `openspec validate apply-moonlight-package-updates --strict` and `scripts/validate.sh`, and verify it ends with `All local checks passed.`

## 3. Hardware [HW]

- [ ] 3.1 With the kiosk running, install a package with a new version through the playbook; verify `dpkg-query -W moonlight-qt` shows it and `NRestarts`/`ActiveEnterTimestamp` of the kiosk changed once
- [ ] 3.2 Rebuild the same version, update `moonlight_deb_sha256`, run the playbook; verify the reinstall task ran and the kiosk restarted once
- [ ] 3.3 Run the playbook again; verify `changed=0` and the kiosk was not restarted (AC-ANSIBLE-IDEMPOTENT)
- [ ] 3.4 Repeat 3.2 in maintenance mode; verify the package is reinstalled and the kiosk stays stopped

## Workflow follow-up

- Archive after the [HW] tasks are done; until then the change stays open in `openspec/changes/`.
