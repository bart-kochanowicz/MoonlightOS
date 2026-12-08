# Proposal

## Why

The first boots with the `boot` role (silent-boot-with-logo, 2026-12-08) showed eleven steps on
the TV, where every black screen is the TV syncing to a new picture mode, or the screen being
cleared:

Lenovo logo → black → "GRUB loading / Welcome to GRUB!" → black → the Lenovo logo again → black →
"Loading Linux ..." → black → MoonlightOS logo → black (power sound) → Moonlight menu.

The logs show where they come from. GRUB switches from VGA text to a VBE graphics mode
(`terminal_output gfxterm`), and the second Lenovo logo is the firmware's picture still in video
memory during the 2 s hidden wait. Debian's `/etc/grub.d/10_linux` hard-codes `quiet_boot="0"`, so
"Loading Linux ..." is always printed. The black gap before Moonlight happens after Plymouth has
quit (5.25 s after kernel start) and before Moonlight takes the screen (6.84 s). The likely cause is
the kiosk unit's `TTYReset=yes`, which switches tty1 back to text mode and so drops the retained
logo. HW-21 and HW-22 failed for these reasons.

## What Changes

- **GRUB stays in text mode** (`GRUB_TERMINAL=console` in the role's GRUB drop-in): no VBE mode
  switch, no second Lenovo logo, one TV sync fewer. The menu behind Esc becomes Debian's text menu.
- **GRUB clears the screen** before its hidden wait, through a small `/etc/grub.d/` script of the
  role, so "Welcome to GRUB!" is only seen for the moment GRUB needs to read its configuration.
- **No "Loading Linux" / "Loading initial ramdisk"** on the default entry: the role sets
  `quiet_boot="1"` in `/etc/grub.d/10_linux`. Recovery and "Advanced options" entries still print
  them. The file is a conffile of `grub-common`, so a later Debian change to it can make dpkg ask;
  the playbook sets the line again.
- **The logo stays until Moonlight** in practice: the kiosk unit stops resetting tty1 at start
  (`TTYReset=no`, new kiosk setting `kiosk_tty_reset`, default false). `getty@tty1` resets the
  terminal itself, so the fallback login prompts do not depend on it. This is checked on the TV
  before it is kept; if the gap stays, the cause is measured and recorded instead.
- One switch, `boot_grub_quiet` (default true), for the three GRUB changes; false restores
  Debian's GRUB output and the original `10_linux` line.

Expected sequence: Lenovo logo → black (TV sync to text mode) → at most a flash of GRUB's own text
→ black (sync to 4K when i915 starts) → MoonlightOS logo → Moonlight menu.

Phase: **phase 2**, the "Boot screen" group of `docs/implementation-plan.md`.

Out of scope:

- "GRUB loading." and "Welcome to GRUB!" themselves: the BIOS boot sector and GRUB's core print
  them before any configuration is read; hiding them needs a rebuilt GRUB.
- The Lenovo logo and POST time (about 21 s of the 28 s to the menu): BIOS settings, not Ansible.
  Worth a look by hand (for example a quick boot option), recorded separately.
- Switching the client from BIOS to UEFI boot. Only then could the firmware's picture mode be kept
  into Linux without a sync, but it means a new boot partition and boot loader install.
- A smaller initramfs (`MODULES=dep`); a possible boot time gain, separate change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `boot-screen` (introduced by the open change silent-boot-with-logo): boot loader text kept off
  the TV, and the fewest picture changes between the firmware logo and the Moonlight menu.

## Impact

- `ansible/roles/boot` (GRUB drop-in template, a new `/etc/grub.d/` script, a task editing
  `/etc/grub.d/10_linux`, defaults), `ansible/roles/kiosk` (unit template, defaults),
  `group_vars/moonlight_clients.yml`, the render test, docs (troubleshooting section 9,
  implementation plan).
- The playbook runs `update-grub`; the kiosk unit change restarts the kiosk once.
- [HW] checks: the new sequence on the TV (count the black screens, record the time to the menu);
  Esc and Shift still open the text menu; recovery entries still print their text; maintenance mode
  and the crash loop still show a usable login prompt on tty1 with `TTYReset=no`; the kiosk still
  comes back after a crash; `boot_grub_quiet: false` restores the old GRUB output; a second run
  reports `changed=0`.
