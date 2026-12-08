# Design

## Context

See proposal.md for the observed sequence. Facts from the client (2026-12-08, after
silent-boot-with-logo):

- BIOS boot, `grub-pc` and `grub-common` 2.12-9+deb13u4. `/boot/grub/grub.cfg` has
  `insmod gfxterm` and `terminal_output gfxterm` (Debian's default when `GRUB_TERMINAL` is unset and
  a font is available), then `timeout_style=hidden`, `timeout=2`. A `recordfail` branch sets
  `timeout=30` without the hidden style after a failed boot.
- `/etc/grub.d/10_linux` (a conffile of `grub-common`) sets `quiet_boot="0"` on line 24 and prints
  the "Loading" lines only when `quiet_boot` is 0 or the entry is not the "simple" default entry.
- Kernel log: i915 initialises 3.96 s after kernel start (from the initramfs), Plymouth starts at
  4.10 s, `plymouth-quit.service` finishes at 5.25 s, the kiosk's first log line is at 5.68 s, and
  SDL captures the DRM master from Qt EGLFS at 6.84 s. The black gap with the power sound lies
  between the last two numbers.
- The kiosk unit has `TTYReset=yes`, `TTYVHangup=yes`, `TTYVTDisallocate=yes`. systemd's reset of
  the TTY at start includes switching a VT to text mode (`KDSETMODE KD_TEXT`), which ends a retained
  Plymouth picture. `getty@.service` sets `TTYReset=yes` itself.

## Goals / Non-Goals

**Goals:** every picture change that comes from our configuration is gone; each removal can be
undone with one setting.

**Non-Goals:** text printed before GRUB reads `grub.cfg`; firmware behaviour; UEFI.

## Decisions

**`GRUB_TERMINAL=console`** in `moonlightos-boot.cfg` when `boot_grub_quiet` is true. GRUB then
stays in the VGA text mode the BIOS already uses: no VBE mode set, so no TV sync and no stale
firmware picture. The kernel also starts from text mode, as it did before (`gfxpayload` is only
used with gfxterm). Rejected: keeping gfxterm and setting `GRUB_GFXMODE` (still a mode change), or a
black background image (still a mode change, plus a file to ship).

**A `clear` from `/etc/grub.d/06_moonlightos_clear`**, a two-line script owned by the role that
prints the GRUB `clear` command after `05_debian_theme`. Everything in `grub.cfg` runs before the
hidden wait, so the wait is a black text screen. Removed when the switch is off.

**`quiet_boot="1"` in `/etc/grub.d/10_linux` with `ansible.builtin.replace`**, matching the exact
line `quiet_boot="0"`. The default entry then has no "Loading" lines; the advanced and recovery
entries keep them (Debian's own condition). Turning the switch off writes `quiet_boot="0"` back,
which is the shipped content, so dpkg sees the conffile as unmodified again. If a `grub-common`
update ships a changed `10_linux`, dpkg asks (or keeps the local file in a non-interactive run); a
later playbook run sets the line again on the new file. If the line is not found (Debian changed
the script), the task changes nothing and the "Loading" lines come back; that is visible on the TV
and harmless.
Rejected: a copy of `10_linux` with `10_linux` disabled (ours would drift from Debian's), a
generated duplicate entry list (two sets of entries in the menu), `dpkg-divert` (more moving parts
for one line).

**`TTYReset=no` for the kiosk** (template line from `kiosk_tty_reset`, default false). The fallback
login prompts are started by `getty@tty1.service`, whose own `TTYReset=yes` puts tty1 back into text
mode, and logind restores the VT when the kiosk's session ends. `TTYVHangup=` and
`TTYVTDisallocate=` stay: hang-up does not change the VT mode, and deallocating the active VT only
clears its text buffer. This is the hypothesis for the black gap; the [HW] tasks check it before the
change is kept. If the gap stays with `TTYReset=no`, the next suspect is Qt EGLFS doing a full mode
set; the tasks then record which mode Plymouth and Qt use (`plymouth.debug` and
`i915_display_info`) and the result decides a follow-up, not this change.
Rejected: starting the kiosk before `plymouth-quit-wait.service` (two DRM masters at once), or
calling `plymouth deactivate` from the session launcher (Plymouth would still own the screen while
Qt starts).

**One switch, `boot_grub_quiet`**, for the three GRUB parts, since they only make sense together;
`kiosk_tty_reset` is a kiosk setting because it is part of the kiosk unit.

## Risks / Trade-offs

- [The text-mode menu looks plainer] → it is only seen after Esc.
- [The conffile edit is undone by an upgrade answer] → the next playbook run sets it again; the
  render test cannot cover this, the [HW] check after an upgrade can.
- [Without `TTYReset` at kiosk start, a terminal left in an odd state by a previous program on tty1
  stays odd] → nothing but getty and the kiosk use tty1, and getty resets it; Qt and SDL do not read
  the terminal. AC-KIOSK-CRASHLOOP and AC-KIOSK-REPAIR are run again.
- [GRUB's `clear` hides a GRUB error message on a broken disk] → errors before `grub.cfg` (the
  ones that matter for a broken disk) are printed before it runs; after it, the menu is one key
  away.

## Migration Plan

Merge, run the playbook at the machine (it runs `update-grub` and restarts the kiosk once), cold
boot with the TV on. Rollback: `boot_grub_quiet: false` and/or `kiosk_tty_reset: true`, run the
playbook, reboot.
