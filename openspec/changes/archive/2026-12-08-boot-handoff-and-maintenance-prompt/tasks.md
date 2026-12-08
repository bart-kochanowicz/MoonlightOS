# Tasks

## 1. Hand-off [LOCAL]

- [x] 1.1 Kiosk unit: replace `After=… plymouth-quit-wait.service` with `After=plymouth-start.service` and add the `plymouth deactivate` `ExecStartPre=` (root, ignored failure, guarded by `command -v`). Verify the render test asserts both lines and that `plymouth-quit-wait` is gone. Mutation: the old `After=… plymouth-quit-wait.service` fails the test
- [x] 1.2 Boot role: `files/plymouth-handoff-wait` (sh) and the `plymouth-quit.service` drop-in (`After=moonlight-kiosk.service`, `ExecStartPre=-…plymouth-handoff-wait`, the existing `--retain-splash` lines), installed when splash and retain are on. Verify shellcheck passes, the render test checks the drop-in, and the helper returns 0 at once with a missing state file and with an inactive kiosk (run with stub paths). 2026-12-08 with a stub `systemctl` and state files: inactive kiosk → 0 s; no debugfs → 0 s; Moonlight on screen → 0 s; replaced after 2 s → 2 s; never replaced → message and 10 s (deadline by the clock); shellcheck 0.11.0 clean

## 2. Cursor [LOCAL]

- [x] 2.1 Append `vt.global_cursor_default=0` to the splash line of the GRUB drop-in, and add `moonlightos-cursor.service` (oneshot, writes 1 back after `plymouth-quit.service`), enabled with the splash and removed without it. Verify the render test's sourced kernel line and the unit's content

- [x] 2.2 The VGA hardware cursor (the "_" still seen after 2.1, 2026-12-08): the GRUB clear script also emits `insmod iorw` and `outb 0x3d4 0x0a` / `outb 0x3d5 0x20`. Verify the render test checks the script's output and shellcheck passes. Tried by hand on the client first (cold boot: no cursor, no GRUB error)

## 3. Maintenance prompt [LOCAL]

- [x] 3.1 Kiosk role: `moonlightos-maintenance-getty.service` as in the design, enabled. Verify ansible-lint passes and the render test checks its condition and ordering

## 4. Docs and integration [LOCAL]

- [x] 4.1 Troubleshooting section 9 (hand-off, cursor, maintenance prompt) and the implementation plan (expected sequence, HW-21). Verify the address check passes
- [x] 4.2 Run `openspec validate boot-handoff-and-maintenance-prompt --strict` and `scripts/validate.sh`; verify it ends with `All local checks passed.`. 2026-12-08: both pass (ansible-lint 26.11.1, shellcheck 0.11.0 in a scratch venv), `All local checks passed.`

## 5. Hardware [HW]

- [x] 5.1 Run the playbook twice; the second run reports `changed=0`. 2026-12-08: first run `changed=10`, second `changed=0`; `systemd-analyze verify` of the three units printed nothing. After #22: `changed=2`, then `changed=0`
- [ ] 5.2 Three cold boots: record the steps on the TV and the time to the menu; expect Lenovo logo → black → black → MoonlightOS logo → Moonlight menu, no cursor (AC-BOOT-SILENT, AC-BOOT-HANDOFF, HW-21). 2026-12-08: after #21 the hand-off worked (`plymouth-quit` waited 1.7 s for Moonlight's picture, no black gap) but the VGA cursor still blinked; with #22 the user saw Lenovo logo → black → black → MoonlightOS logo → Moonlight, no cursor; 21 s from the power button to the menu on the last cold boot. One more timed cold boot to go. Third timed cold boot: Waived by the user on 2026-12-08 after the other checks passed; not run
- [x] 5.3 Maintenance mode on and reboot: a login prompt with a cursor on tty1 (AC-KIOSK-REPAIR, AC-BOOT-FALLBACK); `off` brings the kiosk back. 2026-12-08: logo, then a login prompt on tty1 with a blinking cursor and visible typing; `off` brought the kiosk back (AC-KIOSK-REPAIR passed)
- [x] 5.4 Crash loop (`kiosk_extra_env: {QT_QPA_PLATFORM: none}`) and `sudo pkill -KILL moonlight-qt`: a prompt with a cursor after the start limit, the menu back within 10 s after the kill (AC-KIOSK-CRASHLOOP, AC-KIOSK-CRASH). 2026-12-08: crash loop `failed` after `NRestarts=5` in 14 s, prompt with cursor; `pkill -KILL moonlight-qt` → new process with its buffer on screen after 3.6 s (AC-KIOSK-CRASHLOOP, AC-KIOSK-CRASH passed)
- [x] 5.5 Record the results with the open results of silent-boot-with-logo and fewer-boot-screen-changes. Recorded in `docs/implementation-plan.md` and the task files (#23)

## Workflow follow-up

- Archive after silent-boot-with-logo and fewer-boot-screen-changes.
