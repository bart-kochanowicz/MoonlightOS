# Tasks

## 1. Kiosk unit [LOCAL]

- [x] 1.1 Remove `Wants=network-online.target` and `network-online.target` from `After=` in `ansible/roles/kiosk/templates/moonlight-kiosk.service.j2`, keeping the other ordering, and verify the rendered unit with `scripts/validate.sh`
- [x] 1.2 Add an assertion to `ansible/tests/render-case.yml` that the rendered unit does not contain `network-online.target`, and verify it fails against the old template and passes against the new one
- [x] 1.3 Add AC-KIOSK-BOOT-OFFLINE to the phase 2 table in `docs/implementation-plan.md` and verify it reads like the neighbouring criteria

## 2. Integration [LOCAL]

- [x] 2.1 Run `openspec validate start-kiosk-without-network --strict` and `scripts/validate.sh`, and verify it ends with `All local checks passed.`

## 3. Hardware [HW]

- [x] 3.1 Run the playbook twice; verify the first run changes the unit and restarts the kiosk once, and the second reports `changed=0`. The unit on the client has no `network-online.target` (checked 2026-12-08). 2026-12-08: with all roles applied, every second run reported `changed=0` and ran no handlers, so the kiosk was not restarted (runs after the EDID pin removal, PR #16, and PR #17). The first run that changed the unit was not recorded on its own
- [ ] 3.2 Cold boot with the network cable unplugged; verify the menu is on the TV within 60 s (AC-KIOSK-BOOT-OFFLINE) and record the time
- [ ] 3.3 Plug the cable in at the menu; verify a manually added host and, if present, an mDNS-discovered host become reachable without restarting Moonlight, and record the result as HW-13 in the HW register
- [x] 3.4 Cold boot with the network up; verify AC-KIOSK-BOOT still passes. 2026-12-08 with the network up: nine normal boots (power-button cold boots and reboots), kiosk started about 5 s after kernel start, the user timed 21 s from the power button to the menu (AC-KIOSK-BOOT)

## Workflow follow-up

- Archive after the [LOCAL] work is merged only if the [HW] tasks are done; otherwise leave the change
  open in `openspec/changes/` until the M720q test.
