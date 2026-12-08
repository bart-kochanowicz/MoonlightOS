# Tasks

## 1. Script [LOCAL]

- [x] 1.1 Add `scripts/make-tv-edid.py`: replace the 3840x2160@60 DTD with a reduced-blanking timing (`--clock`, default 540 MHz), swap VICs above 340 MHz at 4K and up for VIC 16 in the video and 4:2:0 video data blocks, fix checksums
- [x] 1.2 Run it on the TV's EDID and verify the result matches the EDID tested by hand (same DTD, VICs 96/97/101/102 gone, audio block unchanged)

## 2. Hardware role [LOCAL]

- [x] 2.1 Add `hardware_edid_override_file` (default empty) and `hardware_edid_override_connector` (default `DP-1`) to the role defaults
- [x] 2.2 When set: install the file under `/usr/lib/firmware/edid/`, an initramfs hook, and a GRUB drop-in with `drm.edid_firmware`; handlers run `update-initramfs -u`, `update-grub`, and apply the file to the running driver through debugfs, then restart the kiosk
- [x] 2.3 When empty: remove the file, the hook and the drop-in, with the same update handlers
- [x] 2.4 Git-ignore `ansible/inventory/edid/`, render the GRUB drop-in in the template test, and document the workflow in `docs/first-test-m720q.md` and `docs/troubleshooting.md`

## 3. Integration [LOCAL]

- [x] 3.1 Run `openspec validate pin-tv-edid-for-4k60 --strict` and `scripts/validate.sh`, and verify it ends with `All local checks passed.`

## 4. Hardware [HW]

- [x] 4.1 Run the playbook twice with the pin set; verify the first run installs it and the second reports `changed=0`. 2026-12-07: first run changed=10 (file, hook, GRUB drop-in, update-initramfs, update-grub, applied at once, kiosk restarted), second run changed=0
- [x] 4.2 Reboot; verify `/proc/cmdline` has `drm.edid_firmware`, the connector lists 3840x2160@60 at 540 MHz and no 594 MHz mode, and the menu runs at 540 MHz. 2026-12-07: all three hold, the ELD is valid (`LG TV SSCR2`)
- [x] 4.3 Start a 4K60 stream; verify it stays at 540 MHz, does not flicker, and has sound. Result 2026-12-07, did not pass: the stream stayed at 540 MHz with sound, but dropped out every few minutes and more often the longer it ran. The Co2 cable caused this, not the pin: at 594 MHz the same cable flickered or lost the signal at once. Superseded: the UGREEN DP139 adapter carries 594 MHz, and the pin was removed (task 4.4)
- [x] 4.4 After the new adapter arrives: remove the setting, run the playbook, reboot; verify the TV's own EDID is back. 2026-12-08 with a UGREEN DP139 active adapter: the run removed the file, hook and GRUB drop-in, but "Clear the pinned EDID now" failed: `echo reset` writes 6 bytes and the 6.12 kernel takes only the exact 5-byte `reset` (EIO); fixed with `printf reset` in both handlers. After the reboot `/proc/cmdline` has no `drm.edid_firmware`, the connector EDID is the adapter's own, the menu runs 3840x2160@60 at 594 MHz and the ELD is valid

## Workflow follow-up

- Archive after the [HW] tasks are done (4.4 may be skipped if the pin stays in use; say so then).
