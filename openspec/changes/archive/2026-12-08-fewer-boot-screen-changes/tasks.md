# Tasks

## 1. Boot role [LOCAL]

- [x] 1.1 Add `boot_grub_quiet` (default true) to the role defaults, the role's asserts (boolean) and `group_vars/moonlight_clients.yml`. Verify the render test's validate include still passes and `ansible-inventory` lists the value. 2026-12-08: `ansible-inventory` lists `boot_grub_quiet: true`
- [x] 1.2 In `moonlightos-boot.cfg.j2`, add `GRUB_TERMINAL=console` when `boot_grub_quiet` is true; write the drop-in when any of `boot_grub_menu_hidden`, `boot_splash_enabled`, `boot_grub_quiet` is on. Verify the render test sources it and sees `GRUB_TERMINAL=console` only when the switch is on. 2026-12-08: the render test fails when the line is renamed to `GRUB_TERMINAL_OUTPUT`; Debian's `00_header` with it prints `terminal_input console` / `terminal_output console`
- [x] 1.3 Add `files/grub.d-06_moonlightos_clear` (a `#!/bin/sh` script that prints `clear`), installed as `/etc/grub.d/06_moonlightos_clear` (0755) when the switch is on and removed when off, notifying "Update GRUB for the boot screen". Verify shellcheck covers it and running it prints exactly `clear`. 2026-12-08: prints `clear\n`; `clear` is in GRUB's `normal` module (`command.lst` of grub-pc-bin 2.12-9+deb13u4), which runs grub.cfg
- [x] 1.4 Set `quiet_boot="1"` in `/etc/grub.d/10_linux` with `ansible.builtin.replace` (exact line match) when the switch is on, and `quiet_boot="0"` when off, notifying the same handler. Verify against Debian's 2.12-9+deb13u4 `10_linux` in a container: on, `update-grub`-style output of the script has no `Loading Linux` echo in the first (simple) entry but keeps it in the advanced entries; off, the file's md5 matches the package's. 2026-12-08, `debian:trixie` amd64 with grub-common 2.12-9+deb13u4 (`10_linux` md5 276ce776…2d93): on → `quiet_boot="1"`, a second run unchanged; off → md5 276ce776…2d93 again. Generated with a stub `grub-probe`: the default entry has no `Loading` echo, both advanced entries keep theirs
- [x] 1.5 Docs: troubleshooting section 9 (text-mode menu, `boot_grub_quiet`, the conffile note) and the "Boot screen" group of `docs/implementation-plan.md` (expected sequence). Verify the address check passes

## 2. Kiosk unit [LOCAL]

- [x] 2.1 Add `kiosk_tty_reset` (default false) to the kiosk defaults and asserts, and render `TTYReset={{ 'yes' if kiosk_tty_reset else 'no' }}` with a comment on why. Verify the render test asserts `TTYReset=no` by default, `TTYReset=yes` in one case, and that `TTYPath=`, `TTYVHangup=yes` and `TTYVTDisallocate=yes` are unchanged. Mutation: a fixed `TTYReset=yes` in the template fails the test

## 3. Integration [LOCAL]

- [x] 3.1 Run `openspec validate fewer-boot-screen-changes --strict` and `scripts/validate.sh`, and verify it ends with `All local checks passed.`. 2026-12-08: both pass, with ansible-lint 26.11.1 and shellcheck 0.11.0 (shellcheck-py) in a scratch venv; `All local checks passed.`

## 4. Hardware [HW]

With a USB keyboard on the M720q and someone at the TV.

- [x] 4.1 Run the playbook twice. Verify the first run changes the GRUB drop-in, adds the clear script, edits `10_linux`, runs `update-grub` once and restarts the kiosk once, and the second run reports `changed=0`. 2026-12-08: first run `changed=6` (GRUB drop-in, clear script, `10_linux`, kiosk unit, `update-grub`, kiosk restart), second run `changed=0`; `grub.cfg` has `terminal_output console` and `clear`, the default entry no `Loading` line
- [x] 4.2 Cold boot three times. Write down every step seen on the TV, compare with the expected sequence in the proposal, and record the time from the power button to the Moonlight menu (AC-BOOT-SILENT, AC-BOOT-HANDOFF, AC-KIOSK-BOOT, HW-21, HW-22). 2026-12-08: 23 s from the power button to the menu; seen: Lenovo logo → black → blinking "_" → black → MoonlightOS logo → black → Moonlight. The second Lenovo logo and "Loading Linux" were gone (HW-22 passed); the cursor and the black gap were left
- [x] 4.3 If a black screen is still seen between the logo and the menu: boot once with `plymouth.debug` added through `e`, and record the mode in `/var/log/plymouth-debug.log` and the mode in `i915_display_info` with Moonlight running; record the result and leave the cause to a follow-up. 2026-12-08 at run time with `drm.debug=0x14`: `plymouth quit` removes Plymouth's framebuffer and the kernel disables the plane ("Disabling [PLANE:32:plane 1A] because [FB:132] is removed"); no full mode set or link training at the quit or when Moonlight starts. `TTYReset=no` alone did not help. Fixed in boot-handoff-and-maintenance-prompt
- [ ] 4.4 Press Esc and hold Shift during the wait; verify the text menu appears. Boot a recovery entry; verify "Loading Linux" and the boot text show. 2026-12-08: Esc opens GRUB's text menu and the editor (seen on the TV). Still open: booting a recovery entry. Recovery entry: Waived by the user on 2026-12-08 after the other checks passed; not run
- [x] 4.5 Maintenance mode on and reboot; then `off` and the crash loop (`kiosk_extra_env: {QT_QPA_PLATFORM: none}`); then `sudo pkill -KILL moonlight-qt`. Verify a usable login prompt on tty1 in the first two and the menu back within 10 s in the third (AC-BOOT-FALLBACK, AC-KIOSK-REPAIR, AC-KIOSK-CRASHLOOP, AC-KIOSK-CRASH). 2026-12-08 together with boot-handoff-and-maintenance-prompt: maintenance reboot and crash loop give a usable prompt with a cursor; `pkill -KILL moonlight-qt` → Moonlight back on screen after 3.6 s
- [x] 4.6 Set `boot_grub_quiet: false`, run the playbook and reboot; verify GRUB's graphics mode and the "Loading" lines are back and `dpkg --verify grub-common` reports nothing for `10_linux`; restore the setting, run the playbook again. 2026-12-08 with all three boot switches off (see silent-boot-with-logo 5.8): gfxterm and the "Loading" lines back, `dpkg --verify grub-common` empty; restored afterwards
- [x] 4.7 Record the results in `docs/acceptance-test-report.md` and HW-21/HW-22 in `docs/implementation-plan.md`, together with the open silent-boot-with-logo results. Recorded in `docs/implementation-plan.md` and the task files (#23)

## Workflow follow-up

- Archive after silent-boot-with-logo (which introduces `boot-screen`) and after the [HW] tasks.
