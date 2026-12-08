# Proposal

## Why

After fewer-boot-screen-changes the TV shows: Lenovo logo → black → a blinking "_" → black →
MoonlightOS logo → black → Moonlight menu, 23 s from the power button. A diagnostic session on the
client (2026-12-08, `drm.debug=0x14` at run time, the user watching the TV) found the causes of what
is left, and one older bug:

- **Black before Moonlight.** On `plymouth quit --retain-splash`, Plymouth 24.004.60 removes its
  framebuffer (`RMFB`); the kernel then disables the primary plane ("Disabling [PLANE:32:plane 1A]
  because [FB:132] is removed") and fbcon's buffer comes back, black. There was no full mode set
  and no DP link training, neither then nor when Moonlight started: Qt sets the same 3840x2160 mode.
  A hand-off like GDM's was tried by hand: `plymouth deactivate` (Plymouth drops DRM master, its
  picture stays), start the kiosk, `plymouth quit` only once the plane shows Moonlight's buffer.
  The TV went from the logo straight to the Moonlight menu.
- **Blinking "_".** The text-mode cursor while GRUB waits and until i915 takes over. With
  `vt.global_cursor_default=0` added by hand it was gone, and a login prompt then had no cursor.
- **No login prompt in maintenance mode after a reboot** (older bug, AC-KIOSK-REPAIR was never run
  after a reboot). The kiosk's `Conflicts=getty@tty1.service` drops getty from the boot transaction
  before the kiosk's `ConditionPathExists=!…/maintenance` is checked; the kiosk is then skipped and
  getty never starts. The TV kept the last text, `getty@tty1` was inactive. SSH worked.

## What Changes

- **Hand-off from Plymouth to Moonlight** (`boot_splash_retain`, renamed in the docs to "keep the
  logo until Moonlight"): the kiosk runs `plymouth deactivate` before Moonlight starts and is no
  longer ordered after `plymouth-quit-wait.service`; `plymouth-quit.service` runs after the kiosk
  and first waits, at most 10 s, until no plane shows a framebuffer of `plymouthd` (debugfs
  `dri/*/state`). Without the kiosk (maintenance mode) it quits at once.
- **No cursor during boot:** `vt.global_cursor_default=0` on the normal kernel line (with the
  splash), and a oneshot unit sets it back to 1 once the boot is over, so every later login prompt
  on tty1 (getty resets the terminal) has a cursor again.
- **Login prompt in maintenance mode at boot:** a oneshot unit, only when the maintenance flag
  exists, starts `getty@tty1` after the kiosk job is done.

Phase: **phase 2**, "Boot screen" group, and AC-KIOSK-REPAIR.

Out of scope: the Lenovo logo and POST, GRUB's own text, the TV sync from text mode to 4K (BIOS
boot), a Plymouth with `DRM_IOCTL_MODE_CLOSEFB`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `boot-screen` (from the open change silent-boot-with-logo): the logo hands off to Moonlight with
  no black screen, and no cursor is shown during boot while login prompts keep one.

The maintenance-mode requirement in `remote-maintenance` already says tty1 shows a login prompt
after a reboot; this change makes the system meet it, so that spec does not change.

## Impact

- `ansible/roles/kiosk` (unit template: ordering, `ExecStartPre`; a maintenance getty unit),
  `ansible/roles/boot` (GRUB drop-in, `plymouth-quit` drop-in and its wait helper, cursor unit),
  render test, docs.
- [HW] checks: three cold boots (steps and time); maintenance mode on and reboot (prompt with
  cursor); crash loop and `pkill` (prompt with cursor, menu back); `boot_splash_retain: false`
  restores the old hand-off; a second run reports `changed=0`.
