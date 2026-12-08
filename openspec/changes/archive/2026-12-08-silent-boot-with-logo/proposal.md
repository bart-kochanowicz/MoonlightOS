# Proposal

## Why

Right now, after the Lenovo firmware logo, the TV shows the GRUB menu for 5 seconds, then kernel and
systemd text, then a black screen, and only then the Moonlight menu. That looks like a PC booting,
not a console. The GRUB menu is still the only way to reach recovery boot without SSH, so it can be
hidden but must not be removed.

## What Changes

- A new `boot` role, applied right after `hardware`:
  - **GRUB menu hidden, one key away.** A GRUB drop-in sets `GRUB_TIMEOUT_STYLE=hidden` with a
    2-second wait (`boot_grub_timeout_sec`). Pressing Esc (or F4, or holding Shift) during that wait
    shows the normal menu, including the recovery entries and `e` to edit the kernel line. A hidden
    menu with no wait (0 s) is refused, because nothing could reach the menu then.
  - **Quiet kernel line.** The same drop-in adds `quiet splash loglevel=3` to the normal entries
    (`GRUB_CMDLINE_LINUX_DEFAULT`). Recovery entries do not get it, so they keep their boot text.
  - **Plymouth with the MoonlightOS logo.** `plymouth` is installed with a `moonlightos` theme built
    on the `script` plugin: a black screen with the logo in the middle, no spinner, no messages.
    Debian's Plymouth initramfs hook copies the theme and the DRM drivers (i915 and its firmware
    included), so the logo shows up early, at the TV's mode.
  - **Logo until Moonlight.** `plymouth quit --retain-splash` keeps the last logo frame on screen
    until Moonlight sets its own mode, instead of a black gap (`boot_splash_retain`).
  - Each part can be switched off (`boot_grub_menu_hidden`, `boot_splash_enabled`,
    `boot_splash_retain`); switching it off removes the files the role added and puts Debian's
    `/etc/plymouth/plymouthd.conf` (a conffile of `plymouth`) back.
- `scripts/make-boot-logo.py` draws the logo (an original crescent and the word "MoonlightOS",
  standard library only, deterministic, like `make-power-sound.py`) into a PNG in the role, and can
  write a full-frame preview of how it sits on a 3840x2160 screen.
- Docs: how to reach the GRUB menu and the rescue paths (troubleshooting), the new role in the
  README and `AGENTS.md`, new AC-BOOT-* criteria and HW-19 to HW-22 in the implementation plan.

Phase: **phase 2** (autostart and the kiosk on the TV) in `docs/implementation-plan.md`, as a new
"Boot screen" group of criteria.

Out of scope:

- Hiding the Lenovo firmware logo or changing BIOS settings.
- Patching GRUB or Debian's `/etc/grub.d/10_linux` to drop GRUB's own short text ("Welcome to
  GRUB!", "Loading Linux ..."). If it is visible on the TV (HW-22), that is a follow-up.
- A splash during suspend and resume (Plymouth is not involved there).
- Disk encryption password prompts in the theme (the client has no encrypted disk).
- A local check that the committed PNG matches the script byte for byte (the power sound has none
  either).

## Capabilities

### New Capabilities

- `boot-screen`: what the TV shows from the end of the firmware logo to the Moonlight menu, and at
  power-off: the hidden GRUB menu and how to reach it, the quiet kernel line, the Plymouth logo and
  its hand-off to the kiosk, and the fallbacks that must stay visible (recovery, maintenance mode,
  crash loop).

### Modified Capabilities

None. The kiosk unit is already ordered after `plymouth-quit-wait.service`, and the crash-loop and
maintenance requirements stay as they are; `boot-screen` adds that they stay visible with the logo.

## Impact

- New role `ansible/roles/boot` (defaults, tasks, handlers, a GRUB drop-in template, the Plymouth
  theme, `plymouthd.conf`, a `plymouth-quit.service` drop-in), `ansible/site.yml`,
  `group_vars/moonlight_clients.yml`, the render test, `scripts/make-boot-logo.py`, docs.
- New packages: `plymouth` (Debian 13: 24.004.60-5; the `script` plugin ships in it, so
  `plymouth-themes` is not needed) and `fontconfig` (its initramfs hook needs it). GRUB stays Debian's 2.12 (2.12-9+deb13u4); the client boots
  it in BIOS mode, as recorded in the EDID change.
- Touches boot: the playbook runs `update-grub` and `update-initramfs -u`, and the effect is only
  seen after a reboot. The initramfs grows by the DRM drivers and their firmware (36.7 MB to
  53.8 MB in a Debian 13 container).
- Risk: a mistake here can hide the boot or the login prompt from the TV. SSH and the GRUB menu
  (Esc) stay as ways in, and the first reboot after applying is done with a keyboard attached and
  someone at the machine.
- [HW] checks: Esc reaches the GRUB menu within the 2 s (HW-19); the logo appears at 3840x2160
  through the DP139 adapter (HW-20); the logo stays until the Moonlight menu with no text between
  (HW-21); whether GRUB's "Loading Linux" lines show (HW-22); recovery and the edited kernel line
  give a usable text boot; maintenance mode and the crash loop still show a login prompt on tty1;
  power-off and reboot show the logo; cold boot stays within 60 s (AC-KIOSK-BOOT); a second run
  reports `changed=0`; switching everything off restores today's boot.
