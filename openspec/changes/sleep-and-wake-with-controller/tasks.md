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
- [ ] 4.2 With `power_pad_sleep_grace_sec` lowered for the test (for example 60 in `host_vars`), switch the pad off in the menu; verify the client suspends after the grace period and the journal shows why (AC-POWER-PAD-SLEEP)
- [ ] 4.3 Switch the pad on; verify the client wakes and the menu and the pad work without a kiosk restart, and record the time from pad on to menu (AC-POWER-PAD-WAKE)
- [ ] 4.4 After resume, start a stream; verify picture, sound and the pad (AC-POWER-RESUME)
- [ ] 4.5 Verify the guards: no suspend if the pad comes back within the grace period, during a stream, in maintenance mode, or with an SSH session open
- [ ] 4.6 Set `power_pad_sleep_enabled: false` while a countdown runs; verify the run stops it and the client stays awake. Reboot with the pad off; verify the root hubs have `power/wakeup=enabled` and the client does not suspend at boot
- [ ] 4.7 Repeat 4.3 and 4.4 on the TV through the DP to HDMI adapter

## Workflow follow-up

- Archive after the [HW] tasks are done.
