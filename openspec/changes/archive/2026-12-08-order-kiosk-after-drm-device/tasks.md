# Tasks

## 1. Kiosk role [LOCAL]

- [x] 1.1 Add `ansible/roles/kiosk/files/70-moonlightos-drm.rules` with `SUBSYSTEM=="drm", KERNEL=="card[0-9]*", ENV{DEVTYPE}=="drm_minor", TAG+="systemd"` and a header comment. Install it with a task that notifies a new handler, which reloads udev and triggers `--settle --action=change --subsystem-match=drm`. Verify with `scripts/validate.sh` (ansible-lint and the syntax check pass)
- [x] 1.2 Assert at the start of the role that `kiosk_drm_device` matches `^/dev/[A-Za-z0-9/:._-]+$` and contains neither `//` nor `/.`, with a message naming the setting. Verify by running only that task on localhost (the render test does not run role tasks): the default path passes, and `/dev/dri/card 0`, `dri/card0`, `/dev//dri/card0` and `/dev/dri/./card0` stop the play with the message
- [x] 1.3 In `moonlight-kiosk.service.j2`, set a variable with the escaped device unit name: strip the leading `/`, replace `-` with `\x2d`, replace `/` with `-`, append `.device`. Add `Wants=` and `After=` lines for it with a comment pointing to the udev rule. Verify the rendered unit for the default path contains `dev-dri-by\x2dpath-pci\x2d0000:00:02.0\x2dcard.device` on both lines
- [x] 1.4 Add assertions to `ansible/tests/render-case.yml` that the rendered unit has `Wants=` and `After=` lines naming that exact unit, that `Requires=` and `BindsTo=` are absent, and that `network-online.target` is still absent. Verify they fail against the old template and pass against the new one
- [x] 1.5 Compare the template's escape with `systemd-escape --path --suffix=device /dev/dri/by-path/pci-0000:00:02.0-card` on a machine with systemd (the client, or a Debian container) and verify the strings are identical. Record the command and output in the PR

- [x] 1.6 Bound each wait: add `kiosk_drm_wait_sec` (15) and the derived `kiosk_drm_unit` to the defaults, install `drm-device-wait.conf.j2` as a `JobRunningTimeoutSec=` drop-in for that device unit, and assert `kiosk_start_limit_burst x (kiosk_drm_wait_sec + kiosk_restart_sec) < kiosk_start_limit_interval_sec`. Verify the render test checks the drop-in and the sum, and that on the client a unit ordered after a missing device with a 5 s drop-in starts after 5 s, not 90 s. 2026-12-08: 5 s with either `JobRunningTimeoutSec=` or `JobTimeoutSec=`

## 2. Docs [LOCAL]

- [x] 2.1 Add AC-KIOSK-BOOT-DRM to the phase 2 table in `docs/implementation-plan.md`: "Three cold boots: `systemctl show -p NRestarts moonlight-kiosk` is 0 and `journalctl -b -t moonlight-kiosk` has no `Could not open DRM device`". Verify it reads like the neighbouring criteria
- [x] 2.2 In `docs/troubleshooting.md`, add or update the item for `Could not open DRM device` at boot. Cover checking the device unit with `systemctl list-dependencies moonlight-kiosk.service` and `udevadm info /dev/dri/card0 | grep TAGS`. Verify that `scripts/validate.sh` passes its address and link checks

## 3. Integration [LOCAL]

- [x] 3.1 Run `openspec validate order-kiosk-after-drm-device --strict` and `scripts/validate.sh`, and verify it ends with `All local checks passed.`

## 4. Hardware [HW]

- [x] 4.1 Run the playbook twice. Verify the first run installs the rule, reloads udev and restarts the kiosk once, and the second reports `changed=0`. 2026-12-08: first run changed=4 (rule, unit, udev handler, kiosk restart), second run changed=0. With the drop-in (1.6): first run changed=4 (directory, drop-in, unit, kiosk restart), second run changed=0, and the device unit shows `JobRunningTimeoutUSec=15s`
- [x] 4.2 Without rebooting, verify `systemctl list-dependencies moonlight-kiosk.service` lists the card's device unit as active, and `udevadm info /dev/dri/card0` has `systemd` in `TAGS`. 2026-12-08: both hold; the connector `card0-DP-1` has no `systemd` tag
- [x] 4.3 Cold boot three times. Verify each time that `NRestarts=0`, that there is no `Could not open DRM device` in `journalctl -b -t moonlight-kiosk`, and that the menu is on the TV within 60 s (AC-KIOSK-BOOT-DRM, AC-KIOSK-BOOT). Record the times. 2026-12-08, three `systemctl reboot` runs (warm, not power-on): `NRestarts=0` and no `Could not open DRM device` each time; the device unit was active at 4.61 / 4.38 / 4.45 s and the kiosk 3 ms later; `systemd-analyze` 5.8 / 5.5 / 5.7 s. 2026-12-08 with the boot screen changes: nine normal boots (power-button cold boots and reboots, the crash-loop, maintenance and masked-kiosk test boots left out) all had 0 kiosk restarts and no `Could not open DRM device`; the kiosk started 4.93-5.20 s after kernel start; the user timed 21 s from the power button to the Moonlight menu on the TV
- [x] 4.4 Run AC-KIOSK-CRASHLOOP with a broken setting. Verify the unit still ends failed with a login prompt on tty1, then revert the setting. 2026-12-08 with `kiosk_extra_env: {QT_QPA_PLATFORM: none}`: `failed` after `NRestarts=5` ("Start request repeated too quickly"), `getty@tty1` active, tty1 in front, SSH works. Reverted with `moonlightos-maintenance on`, the playbook, then `off`: kiosk active with `NRestarts=0`

- [x] 4.5 Missing GPU: run the playbook with `-e kiosk_drm_device=/dev/dri/by-path/pci-0000:00:03.0-card` (no such device). Verify each start waits about 15 s and the unit ends failed with a login prompt on tty1, then run the playbook without the override and verify the kiosk is back. 2026-12-08: each cycle was 15.25 s of waiting ("Timed out waiting for device"), about 0.5 s of running and 2 s `RestartSec`. The unit hit the start limit after `NRestarts=9`, 195 s after the playbook started, because the start-limit window opened by test 4.4 ran out partway (see design, fixed window). `getty@tty1` active, tty1 in front. Reverted through maintenance mode, the old drop-in directory removed by hand, kiosk active with `NRestarts=0`

## Workflow follow-up

- Archive after the [HW] tasks are done. Until the M720q test, leave the change open in
  `openspec/changes/`.
