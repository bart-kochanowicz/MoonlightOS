# Design

## Context

See proposal.md for the measurements. Also from the client:

- `getty@.service` (systemd 257): `After=systemd-user-sessions.service plymouth-quit-wait.service
  getty-pre.target`, `TTYReset=yes`. `plymouth-quit-wait.service` runs `plymouth --wait`.
- `/sys/module/vt/parameters/global_cursor_default` is writable (0644). The kernel's terminal
  reset (`ESC c`, sent by systemd's `TTYReset=`) sets a console's cursor from that value.
- debugfs `dri/<n>/state` lists each plane's framebuffer with `allocated by = <comm>`: after
  `plymouth deactivate` plane 1A kept `fb=130 allocated by = plymouthd`; once Moonlight drew,
  `fb=137 allocated by = moonlight-qt`.

## Decisions

**Hand-off, GDM style.** Kiosk unit: `ExecStartPre=-+/bin/sh -c '…plymouth deactivate…'` (root,
failure ignored, skipped when `plymouth` is not installed) and `After=plymouth-start.service`
instead of `After=plymouth-quit-wait.service`. Deactivating drops Plymouth's DRM master but keeps
its framebuffer scanned out, so Qt can take the master and replace the picture with a plain page
flip (same mode, no TV sync). The boot role's `plymouth-quit.service` drop-in (when
`boot_splash_retain`) adds `After=moonlight-kiosk.service` and
`ExecStartPre=-/usr/local/libexec/moonlightos/plymouth-handoff-wait`: returns at once when the kiosk
is not active or activating, otherwise polls debugfs every 0.1 s until no plane is
`allocated by = plymouthd`, for at most 10 s (`plymouth-quit.service` has `TimeoutSec=20`). Then
`plymouth quit --retain-splash` as before; by then Plymouth's buffer is no longer on screen, so its
removal disables nothing.
Rejected: a fixed sleep (too short on a slow start, too long otherwise); quitting from the kiosk
session launcher (it runs as the kiosk user); a newer Plymouth with `CLOSEFB` (not in Debian 13).

`getty@tty1` stays ordered after `plymouth-quit-wait.service`, so a fallback prompt waits at most
the 10 s of the hand-off.

**Cursor.** The blinking "_" seen on the TV is the VGA hardware cursor that BIOS and GRUB leave
on; with `quiet`, Linux prints nothing before i915 takes over and so never touches it. The
fewer-boot-screen-changes clear script therefore also emits `insmod iorw`, `outb 0x3d4 0x0a`,
`outb 0x3d5 0x20` (CRTC cursor start register, bit 5 "cursor off"); `outb` is in grub-pc 2.12's
`iorw` module (BIOS boot, no lockdown). Tried by hand on 2026-12-08: no cursor, no GRUB error.
`vt.global_cursor_default=0` is appended with `splash` in the GRUB drop-in.
`moonlightos-cursor.service` (oneshot, boot role, `After=plymouth-quit.service`, wanted by
multi-user) writes 1 back. The kiosk never resets tty1 (`TTYReset=no`), so its console stays
without a cursor; getty's reset gives every login prompt its cursor. Rejected: leaving the cursor
off for good (a prompt without a cursor, seen on the TV).

**Maintenance prompt at boot.** `moonlightos-maintenance-getty.service` (kiosk role): oneshot,
`ConditionPathExists=/etc/moonlightos/maintenance`, `After=moonlight-kiosk.service`,
`ExecStart=systemctl start --no-block getty@tty1.service`, wanted by multi-user. The kiosk keeps
`Conflicts=getty@tty1.service`, which is still needed when the kiosk starts.
Rejected: dropping the `Conflicts=` (getty and Moonlight on one VT); disabling the kiosk in
maintenance mode (the playbook enables it again).

## Risks / Trade-offs

- [debugfs is not mounted] → the helper finds no state file and returns; the old black gap comes
  back, nothing else changes.
- [The kiosk starts before Plymouth showed anything] → deactivate on an inactive daemon is a no-op.
- [Moonlight never draws (crash loop)] → Plymouth quits after 10 s; the fallback prompt comes
  later by that much.
