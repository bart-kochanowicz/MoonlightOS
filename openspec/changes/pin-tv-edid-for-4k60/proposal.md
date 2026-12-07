# Proposal

## Why

On the LG TV, the DP-to-HDMI cable in use (converter in the DP plug) loses the signal with the
standard 4K60 timing (CTA VIC 97, 594 MHz), but carries 4K60 with reduced horizontal blanking at
540 MHz, which the TV accepts. Setting that timing in Qt's KMS configuration is not enough: when a
stream starts, Moonlight picks the display mode matching the stream from the connector's mode list
and switches back to 594 MHz, and the TV loses the signal.

A manual test on 2026-12-07 handed the driver a copy of the TV's EDID in which 4K60 is 540 MHz and
the 594 MHz codes are gone (debugfs `edid_override`). The menu and a 4K60 HEVC stream then ran at
540 MHz, stable, with sound. That override is lost on reboot. The same cable also hands out a generic
1080p EDID when it fails to read the TV at power on, which a pinned EDID avoids as well.

## What Changes

- `scripts/make-tv-edid.py` makes the pinned EDID from the TV's own: it replaces the 3840x2160@60
  detailed timing with a reduced-blanking one (default 540 MHz) and swaps the CTA video codes above
  340 MHz at 4K and up for 1080p60. Audio and HDMI data blocks stay.
- The `hardware` role, when `hardware_edid_override_file` is set, installs the file as
  `/usr/lib/firmware/edid/moonlightos-tv.bin`, adds it to the initramfs, adds
  `drm.edid_firmware=<connector>:edid/moonlightos-tv.bin` to the kernel command line through a GRUB
  drop-in, and applies it to the running driver until the next boot. Empty (the default) removes
  all of that.
- The file is per TV and stays local (`ansible/inventory/edid/`, git-ignored); `host_vars` points
  to it.

Phase: **phase 2** (Ansible, kiosk on the TV) in `docs/implementation-plan.md`.

Out of scope:

- Fixing the link itself: an active DP 1.2 to HDMI 2.0 adapter is on order; with it the standard
  timing may work and the pin can be removed.
- Generating the EDID automatically on the client.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `client-hardware`: an optional pinned TV EDID for the display connector.

## Impact

- `ansible/roles/hardware` (defaults, tasks, handlers, a template, an initramfs hook),
  `scripts/make-tv-edid.py`, `.gitignore`, the render test, docs.
- Needs a reboot to take effect from boot on; the playbook applies it to the running driver at once.
- While pinned, changes in the TV's settings (Deep Colour, audio format) are not seen by the client.
- [HW] checks: after a reboot the connector lists 3840x2160@60 at 540 MHz only, the menu and a 4K60
  stream run at that mode with sound; removing the setting restores the TV's own EDID.
