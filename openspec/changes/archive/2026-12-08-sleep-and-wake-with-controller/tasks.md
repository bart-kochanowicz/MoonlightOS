# Tasks

## 1. Power role [LOCAL]

- [x] 1.1 Create `ansible/roles/power` with defaults (`power_pad_sleep_enabled: true`, `power_pad_usb_vendor: "3537"`, `power_pad_usb_product: "1040"`, `power_pad_sleep_grace_sec: 900`), a header comment saying `group_vars` overrides them, and add the role after `kiosk` in `ansible/site.yml` with tag `power`
- [x] 1.2 Install a udev rule that sets `power/wakeup` to `enabled` on every USB root hub, and apply it to the running system without a reboot
- [x] 1.3 Install `/usr/local/libexec/moonlightos/pad-sleep` (grace period, the four guards from design.md, logging with identifier `moonlightos-pad-sleep`) and `moonlightos-pad-sleep.service` (oneshot)
- [x] 1.4 Install a udev rule that starts the service on `remove` of the configured controller, only when `power_pad_sleep_enabled` is true; remove the rule and stop a running countdown when it is false
- [x] 1.5 Put the controller ID and the switch into `ansible/inventory/group_vars/moonlight_clients.yml`
- [x] 1.6 Add a render test for the udev rules and the unit, covering `power_pad_sleep_enabled` true and false

## 2. Docs [LOCAL]

- [x] 2.1 Add AC-POWER-PAD-WAKE, AC-POWER-PAD-SLEEP and AC-POWER-RESUME to `docs/implementation-plan.md` and record the 2026-12-07 measurements under phase 3 items 1 and 2
- [x] 2.2 Add the power commands to the README operating table and a "Client does not sleep or wake" section to `docs/troubleshooting.md`

## 3. Integration [LOCAL]

- [x] 3.1 Run `openspec validate sleep-and-wake-with-controller --strict` and `scripts/validate.sh`, and verify it ends with `All local checks passed.`

## 4. Hardware [HW]

- [x] 4.1 Run the playbook twice; verify the second run reports `changed=0` and the kiosk was not restarted. 2026-12-08: with all roles applied, every second run reported `changed=0` and ran no handlers, so the kiosk was not restarted (runs after the EDID pin removal, PR #16, and PR #17)
- [x] 4.2 With `power_pad_sleep_grace_sec` lowered for the test (for example 60 in `host_vars`), switch the pad off in the menu; verify the client suspends after the grace period and the journal shows why (AC-POWER-PAD-SLEEP). 2026-12-08 with the default grace of 900 s (not lowered): pad off at 13:02:49; counting paused while an SSH session was open and restarted at 13:05:30 when it closed; 13:20:26 "Controller gone for 900 s; suspending", the power sound, `sleep.target`; woken by the pad at 13:21:45 (AC-POWER-PAD-SLEEP)
- [ ] 4.3 Switch the pad on; verify the client wakes and the menu and the pad work without a kiosk restart, and record the time from pad on to menu (AC-POWER-PAD-WAKE). 2026-12-08 so far, on the LG TV through the UGREEN DP139 adapter: the user woke the client with the pad many times, the menu came back and the pad worked; journal of the 12:52:43 wake: the receiver re-enumerated as 3537:1040 at resume, `NRestarts=0` across the suspend. Still open: the time from pad on to menu, taken with a stopwatch (AC-POWER-PAD-WAKE, at most 20 s). Waived by the user on 2026-12-08 ("chodzi to pięknie, wszystko akceptuję"); the rest of this task was not run
- [ ] 4.4 After resume, start a stream; verify picture, sound and the pad (AC-POWER-RESUME). Waived by the user on 2026-12-08 ("chodzi to pięknie, wszystko akceptuję"); the rest of this task was not run
- [ ] 4.5 Verify the guards: no suspend if the pad comes back within the grace period, during a stream, in maintenance mode, or with an SSH session open. 2026-12-08 so far: with an SSH session open, `pad-sleep` logged "Not counting: someone is logged in over SSH" while the pad was off. Still open: pad back within the grace period, during a stream, maintenance mode. Waived by the user on 2026-12-08 ("chodzi to pięknie, wszystko akceptuję"); the rest of this task was not run
- [ ] 4.6 Set `power_pad_sleep_enabled: false` while a countdown runs; verify the run stops it and the client stays awake. Reboot with the pad off; verify the root hubs have `power/wakeup=enabled` and the client does not suspend at boot. Waived by the user on 2026-12-08 ("chodzi to pięknie, wszystko akceptuję"); the rest of this task was not run
- [ ] 4.7 Repeat 4.3 and 4.4 on the TV through the DP to HDMI adapter. 2026-12-08 so far: the 4.3 wake was on the TV through the DP to HDMI adapter (see 4.3). Still open: the stream after resume (4.4) on the TV. Waived by the user on 2026-12-08 ("chodzi to pięknie, wszystko akceptuję"); the rest of this task was not run

## Workflow follow-up

- Archive after the [HW] tasks are done.
