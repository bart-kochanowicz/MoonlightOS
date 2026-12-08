# Design

## Context

See proposal.md. What the current setup gives this change:

- The client boots Debian's GRUB 2.12 in BIOS mode (recorded in the EDID change), so the screen is
  in VGA text mode until i915 takes over. i915 is not in the initramfs today (`MODULES=most`); it
  loads from the root file system. Plymouth needs a DRM device to draw.
- Checked in a Debian 13 amd64 container (initramfs-tools 0.148.4, linux-image 6.12.121-1,
  plymouth 24.004.60-5): installing `plymouth` makes Debian's hook copy
  `kernel/drivers/gpu/drm` (with `MODULES=most`; with `dep` the drivers of the bound DRM devices),
  so `i915.ko.xz` and 44 `firmware/i915/` files land in the initramfs, which grew from 36.7 MB to
  53.8 MB. `/etc/plymouth/plymouthd.conf` is a conffile of `plymouth` (only comments, "Administrator
  customizations go in this file"); the defaults name the `ceratopsian` theme from
  `plymouth-themes`. `plymouth-quit.service` is `Type=oneshot` with `ExecStart=-/usr/bin/plymouth quit`.
  For any graphical theme the hook also copies `/etc/fonts/fonts.conf` and runs `fc-cache`; without
  the `fontconfig` package `update-initramfs` fails (return 1, then 127). The missing
  `label-pango.so` only gives a warning; the theme draws no text.
- Not checked off the machine: that the script plugin draws `moonlightos.script` as intended.
  `plymouthd` with the X11 renderer under Xvfb in the container stopped at opening a terminal, so
  the first real rendering is on the TV (HW-20).
- `/etc/default/grub.d/` is already used by the `hardware` role (`moonlightos-edid.cfg`, which
  appends to `GRUB_CMDLINE_LINUX_DEFAULT`); the pattern is reused.
- The kiosk unit is ordered `After=plymouth-quit-wait.service` and owns tty1 (`TTYReset=`,
  `TTYVHangup=`, `TTYVTDisallocate=`); `getty@tty1` is its `OnFailure=` and conflicts with it.
- `base` sets `kernel.printk = 3 4 1 3` once sysctl runs; before that the kernel uses its default
  level.
- Warm reboots take about 5.5-5.8 s in `systemd-analyze` (order-kiosk-after-drm-device, 4.3);
  AC-KIOSK-BOOT allows 60 s.
- Debian 13: `plymouth` 24.004.60-5 ships `script.so`, the DRM renderer and the initramfs-tools hook;
  `two-step.so` is in `plymouth-themes`. GRUB's manual: with `GRUB_TIMEOUT_STYLE=hidden`, GRUB waits
  `GRUB_TIMEOUT`, and Esc, F4 or a held Shift during the wait shows the menu.

## Goals / Non-Goals

**Goals:**

- Every setting that changes the boot is a role variable with a site value in
  `group_vars/moonlight_clients.yml`, and every part can be removed by a variable.
- What can be checked off the machine is: the rendered GRUB drop-in is checked by sourcing it in a
  shell, the theme files by the render test, the initramfs contents in a Debian 13 container, and
  the logo by eye from the script's preview.

**Non-Goals:**

- Writing `/etc/default/grub` itself; only a drop-in is added.
- A theme that works for other screens or other clients. It is drawn for 3840x2160 and scales.

## Decisions

**A new `boot` role, after `hardware`.** The boot screen is neither hardware support nor part of the
kiosk session. A role of its own keeps its switches and its `update-grub`/`update-initramfs`
handlers together. Its handlers get role-specific names (for example "Update GRUB for the boot
screen"), so they do not collide with the `hardware` role's handlers of the same purpose; if both
roles change something in one run, `update-grub` runs twice, which is harmless.
Rejected: adding it to `hardware` (it would mix two unrelated features in one task file) or to
`base` (which runs before `hardware`, while both touch the same GRUB variable).

**One GRUB drop-in, `/etc/default/grub.d/moonlightos-boot.cfg`.** It sets, depending on the
switches:

```sh
GRUB_TIMEOUT_STYLE=hidden
GRUB_TIMEOUT=2
GRUB_CMDLINE_LINUX_DEFAULT="$GRUB_CMDLINE_LINUX_DEFAULT quiet splash loglevel=3"
```

Appending keeps whatever `/etc/default/grub` and the EDID drop-in add; a duplicate `quiet` is
harmless. `GRUB_CMDLINE_LINUX_DEFAULT` is only used for the normal entries, so recovery stays
verbose. With both switches off, the file is removed. A file, not `lineinfile` on
`/etc/default/grub`, so removing it restores Debian's settings exactly, and the role stays
idempotent.
Rejected: `GRUB_TIMEOUT=0` with a held Shift only (Shift detection on a USB keyboard is not
reliable, and a missed key means no menu at all); `GRUB_TIMEOUT_STYLE=countdown` (prints a
countdown on the TV).

**Plymouth's `script` plugin for the theme.** The theme is three files in
`/usr/share/plymouth/themes/moonlightos/`: `moonlightos.plymouth`, `moonlightos.script` and
`logo.png`. The script sets a black background, places the logo in the middle, scaled by
`Window.GetWidth() / 3840` (so 1:1 on the TV, half size at 1080p), and registers no message,
progress or password callbacks, so nothing else is drawn. `/etc/plymouth/plymouthd.conf` selects it
(`Theme=moonlightos`, `ShowDelay=0`) through a template rather than `plymouth-set-default-theme`,
so the run is idempotent. The file is a conffile meant for administrator changes; with the splash
off the role writes Debian's content back (same checksum, so dpkg sees it as unmodified) instead of
deleting it, which dpkg would remember as a deliberate removal.
Rejected: `two-step` (needs `plymouth-themes`, a set of throbber/animation images and has its own
layout rules), `bgrt` (shows the firmware logo, not ours, and there is no BGRT table in BIOS mode),
the `spinner`/`text` themes (not the logo).

**`fontconfig` is installed with `plymouth`.** The hook needs it (see Context). On the client it
probably comes with Qt already, but the `boot` role runs before `moonlight`, and `--tags boot` must
work on its own.

**i915 in the initramfs comes from Debian's Plymouth hook**, not from a hook of ours. The proposal
planned `/etc/initramfs-tools/hooks/moonlightos-boot` with `manual_add_modules i915`; the container
check above showed Debian's hook already copies i915 and its firmware, so ours would add nothing.
A side effect: with i915 in the initramfs the EDID pin's initramfs copy (hardware role) is used for
real when a pin is set.
Rejected: our own hook (redundant, see above); a line in `/etc/initramfs-tools/modules` (a file
other tools and the admin edit).

**`plymouth quit --retain-splash` through a drop-in** for `plymouth-quit.service`
(`ExecStart=` reset, then `ExecStart=-/usr/bin/plymouth quit --retain-splash`), only when
`boot_splash_retain` is true. The kiosk already starts after Plymouth has quit, and Qt EGLFS sets
its own mode on the DRM device, which replaces the retained frame. The fallback paths depend on the
VT going back to text mode: the kiosk's and getty's `TTYReset=` reset tty1, and logind restores the
VT when the kiosk session ends. That is the main [HW] check (AC-BOOT-FALLBACK); if it fails, the
fix is `boot_splash_retain: false`, which leaves a short black gap.
Rejected for now: running `--retain-splash` only when the maintenance flag is absent (a crash loop
would still need the reset to work, so it does not remove the [HW] question; add it if the check
shows maintenance boots need it); `plymouth deactivate` from the kiosk unit (Moonlight is not a
Plymouth-aware display server).

**No `vt.global_cursor_default=0`.** It would hide the blinking cursor between Plymouth and
Moonlight, but also on the maintenance and crash-loop login prompt. `--retain-splash` covers the
gap instead.

**The logo is drawn by `scripts/make-boot-logo.py`.** Standard library only (`zlib`, `struct`,
`math`), deterministic, like `make-power-sound.py`. The mark is original: a crescent made of two
circles, and the word "MoonlightOS" set in a small geometric stroke alphabet (lines and arcs with
round ends) drawn by the script, since there is no font library. Edges are anti-aliased from the
distance to each shape. The image is RGBA with a transparent background, about 1100 px wide (under
a third of 3840), in moonlight white with the "OS" in a cool accent colour; exact colours and
proportions are settled by eye during apply. `--preview PATH` writes the full 3840x2160 frame (logo
on black, placed as the Plymouth script places it), so the result can be judged before it reaches
the client. The PNG is committed in the role, like the WAV.
It must not copy Moonlight Qt's icon or any other existing logo.

**Variables** (role defaults, site values in `group_vars/moonlight_clients.yml`):

| Variable | Default | Effect |
| --- | --- | --- |
| `boot_grub_menu_hidden` | `true` | Hidden menu with a wait |
| `boot_grub_timeout_sec` | `2` | Wait for Esc; 1-10 when hidden, asserted |
| `boot_splash_enabled` | `true` | Plymouth, theme, `plymouthd.conf`, `quiet splash loglevel=3` |
| `boot_splash_retain` | `true` | `--retain-splash` drop-in; ignored when the splash is off |

With `boot_splash_enabled: false` the `plymouth` package stays installed; without `splash` on the
kernel line it draws nothing. Removing a package is not needed to restore the boot.

## Risks / Trade-offs

- [A broken drop-in makes `update-grub` fail] → the handler fails and the previous `grub.cfg` stays;
  the render test sources the drop-in in `sh` to catch syntax errors.
- [Esc is not seen in the 2 s on this machine (HW-19)] → raise `boot_grub_timeout_sec`; until it is
  checked, the first reboot after applying is done with a keyboard and someone at the machine.
- [The retained logo hides the login prompt in maintenance mode or after a crash loop] →
  `boot_splash_retain: false`; SSH keeps working in either case.
- [Plymouth draws at the wrong mode, or the TV shows "no signal" during the splash] → the logo is a
  plain image; Plymouth uses the connector's preferred mode, which is the 4K60 mode the kiosk uses
  (HW-18). If not, turn the splash off and record the result.
- [The initramfs grows by the DRM drivers and their firmware, about 17 MB] → record the size before
  and after on the client; `/boot` is on the root file system.
- [Boot gets slower] → hidden menu saves 3 s against today's 5 s menu; record the cold boot time
  (AC-KIOSK-BOOT) and `systemd-analyze` before and after.
- [Plymouth fails to start, e.g. no DRM device] → it falls back to its text mode or nothing; boot
  continues either way.
- [A GRUB or Plymouth package update] → only drop-ins, one conffile and a theme directory are ours, and
  package updates do not touch them; `update-grub` and `update-initramfs` run from the packages'
  own triggers keep including them.

## Migration Plan

1. [LOCAL] Merge with the variables at their defaults; nothing changes on the client until the
   playbook runs.
2. [HW] With a keyboard on the client and someone at the TV: note `/proc/cmdline`, the initramfs
   size and `systemd-analyze`; run the playbook; reboot and press Esc in the wait (menu appears);
   then boot through the checks in tasks.md.
3. Rollback: set `boot_grub_menu_hidden: false` and `boot_splash_enabled: false`, run the playbook
   and reboot. If the client does not reach the kiosk or SSH: Esc, then the recovery entry or the
   edited kernel line (spec: Rescue without the kiosk).

## Open Questions

- Does GRUB print "Welcome to GRUB!" or "Loading Linux ..." on the TV in BIOS mode (HW-22)? If so,
  how long; a follow-up can hide it.
- Does the TV need a moment to lock onto the 4K signal, so that the first second of the logo is
  lost? Only cosmetic; record it.
