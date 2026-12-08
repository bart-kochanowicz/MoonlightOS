# Tasks

## 1. Kiosk role [LOCAL]

- [x] 1.1 Add `ansible/roles/kiosk/files/70-moonlightos-drm.rules` with `SUBSYSTEM=="drm", KERNEL=="card[0-9]*", ENV{DEVTYPE}=="drm_minor", TAG+="systemd"` and a header comment. Install it with a task that notifies a new handler, which reloads udev and triggers `--settle --action=change --subsystem-match=drm`. Verify with `scripts/validate.sh` (ansible-lint and the syntax check pass)
- [x] 1.2 Assert at the start of the role that `kiosk_drm_device` matches `^/dev/[A-Za-z0-9/:._-]+$` and contains neither `//` nor `/.`, with a message naming the setting. Verify by running only that task on localhost (the render test does not run role tasks): the default path passes, and `/dev/dri/card 0`, `dri/card0`, `/dev//dri/card0` and `/dev/dri/./card0` stop the play with the message
- [x] 1.3 In `moonlight-kiosk.service.j2`, set a variable with the escaped device unit name: strip the leading `/`, replace `-` with `\x2d`, replace `/` with `-`, append `.device`. Add `Wants=` and `After=` lines for it with a comment pointing to the udev rule. Verify the rendered unit for the default path contains `dev-dri-by\x2dpath-pci\x2d0000:00:02.0\x2dcard.device` on both lines
- [x] 1.4 Add assertions to `ansible/tests/render-case.yml` that the rendered unit has `Wants=` and `After=` lines naming that exact unit, that `Requires=` and `BindsTo=` are absent, and that `network-online.target` is still absent. Verify they fail against the old template and pass against the new one
- [x] 1.5 Compare the template's escape with `systemd-escape --path --suffix=device /dev/dri/by-path/pci-0000:00:02.0-card` on a machine with systemd (the client, or a Debian container) and verify the strings are identical. Record the command and output in the PR

## 2. Docs [LOCAL]

- [x] 2.1 Add AC-KIOSK-BOOT-DRM to the phase 2 table in `docs/implementation-plan.md`: "Three cold boots: `systemctl show -p NRestarts moonlight-kiosk` is 0 and `journalctl -b -t moonlight-kiosk` has no `Could not open DRM device`". Verify it reads like the neighbouring criteria
- [x] 2.2 In `docs/troubleshooting.md`, add or update the item for `Could not open DRM device` at boot. Cover checking the device unit with `systemctl list-dependencies moonlight-kiosk.service` and `udevadm info /dev/dri/card0 | grep TAGS`. Verify that `scripts/validate.sh` passes its address and link checks

## 3. Integration [LOCAL]

- [x] 3.1 Run `openspec validate order-kiosk-after-drm-device --strict` and `scripts/validate.sh`, and verify it ends with `All local checks passed.`

## 4. Hardware [HW]

- [x] 4.1 Run the playbook twice. Verify the first run installs the rule, reloads udev and restarts the kiosk once, and the second reports `changed=0`. 2026-12-08: first run changed=4 (rule, unit, udev handler, kiosk restart), second run changed=0
- [x] 4.2 Without rebooting, verify `systemctl list-dependencies moonlight-kiosk.service` lists the card's device unit as active, and `udevadm info /dev/dri/card0` has `systemd` in `TAGS`. 2026-12-08: both hold; the connector `card0-DP-1` has no `systemd` tag
- [ ] 4.3 Cold boot three times. Verify each time that `NRestarts=0`, that there is no `Could not open DRM device` in `journalctl -b -t moonlight-kiosk`, and that the menu is on the TV within 60 s (AC-KIOSK-BOOT-DRM, AC-KIOSK-BOOT). Record the times. 2026-12-08, three `systemctl reboot` runs (warm, not power-on): `NRestarts=0` and no `Could not open DRM device` each time; the device unit was active at 4.61 / 4.38 / 4.45 s and the kiosk 3 ms later; `systemd-analyze` 5.8 / 5.5 / 5.7 s. Still open: one cold power-on and the menu seen on the TV
- [ ] 4.4 Run AC-KIOSK-CRASHLOOP with a broken setting. Verify the unit still ends failed with a login prompt on tty1, then revert the setting

## Workflow follow-up

- Archive after the [HW] tasks are done. Until the M720q test, leave the change open in
  `openspec/changes/`.
