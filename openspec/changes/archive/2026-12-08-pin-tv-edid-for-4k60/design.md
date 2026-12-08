# Design

## Context

See proposal.md. The client boots with GRUB (BIOS mode), kernel 6.12, `MODULES=most`; i915 is not
in the initramfs, so it loads from the root file system. The TV's EDID (256 bytes, `LG TV SSCR2`) has
DTD 1 = 3840x2160@60 at 594 MHz, VICs 97, 96, 102, 101 (4K 50/60 at 594 MHz) in the video data block,
and a 4:2:0 capability map. Kaby Lake does not send 4:2:0 over DP, so those entries are unusable.

Measured: 594 MHz flickers or drops out; reduced-blanking 533.25 MHz (CVT-RB, vertical total 2222)
is rejected by the TV; 540 MHz with the CTA vertical timing (vertical total 2250) and reduced
horizontal blanking (total 4000) is accepted and stable once the TV's input settings are right.

## Decisions

**Pin the EDID with `drm.edid_firmware`, not with Qt or Moonlight settings.** Moonlight chooses the
stream's display mode from the driver's mode list, so only a mode list without the 594 MHz entries
keeps it at 540 MHz. The kernel parameter is the documented way to replace a connector's EDID from
boot on. Alternatives:

- Qt KMS modeline only: the menu works, the stream switches to 594 MHz (tested).
- Moonlight windowed/borderless mode: on KMSDRM it still switches the mode (tested).
- debugfs `edid_override` from a systemd unit at boot: works, but debugfs is a debugging interface;
  it is used only to apply the change until the next boot.

**The initramfs gets the file too** (hook with `copy_file`), so the pin keeps working if i915 is
ever loaded from the initramfs. It costs one `update-initramfs -u` when the file changes.

**A script in the repo, the binary outside it.** The EDID is specific to one TV and its settings, so
the file lives in the git-ignored `ansible/inventory/edid/`. The script documents exactly what is
changed and can be re-run after a TV change or a new TV.

**VIC 16 as the replacement code.** Replacing codes in place keeps the block lengths and offsets;
1080p60 is already in the list, so the duplicate adds nothing.

## Risks / Trade-offs

- [TV settings change, or a different TV] → the pinned EDID is stale; re-read the TV with the pin
  removed and re-run the script. Documented in the troubleshooting guide.
- [The TV is not on that connector at boot] → the driver still uses the pinned EDID; the TV mode is
  set when it shows up, as before.
- [A better adapter carries 594 MHz] → remove `hardware_edid_override_file`; the role removes the
  file, the hook and the boot option.
