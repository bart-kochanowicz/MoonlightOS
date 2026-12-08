# Spec Delta

## ADDED Requirements

### Requirement: Boot loader text kept off the TV
When `boot_grub_quiet` is true, the default boot entry SHALL reach the kernel without GRUB
switching to a graphics mode, with the screen cleared before the hidden wait and without "Loading
Linux" or "Loading initial ramdisk" messages. Only text printed before GRUB reads its configuration
MAY flash. Recovery entries SHALL keep their messages. [LOCAL] for the configuration, [HW] for the
screen (AC-BOOT-SILENT, HW-22)

#### Scenario: Default entry
- **WHEN** the client boots the default entry with no key pressed
- **THEN** after the firmware logo the TV shows at most a brief flash of GRUB's own text, then black until the MoonlightOS logo, and no second firmware logo and no "Loading" lines appear

#### Scenario: Menu still reachable
- **WHEN** Esc is pressed during the hidden wait
- **THEN** GRUB shows its text menu with the normal and recovery entries

#### Scenario: Recovery entry
- **WHEN** a recovery entry is booted from the menu
- **THEN** "Loading Linux" and the kernel's boot text are shown

#### Scenario: Quiet GRUB switched off
- **WHEN** `boot_grub_quiet` is false and the playbook runs
- **THEN** the generated GRUB configuration uses Debian's terminal settings again, the role's clear-screen script is gone, and `/etc/grub.d/10_linux` has `quiet_boot="0"` as shipped

### Requirement: Fewest picture changes to the Moonlight menu
On a cold boot with the TV on and no input, the TV SHALL go through no more than these steps: the
firmware logo, a sync to text mode with at most a flash of GRUB's own text, a sync to the 4K mode,
the MoonlightOS logo, and the Moonlight menu, with no black screen between the logo and the menu.
[HW] (AC-BOOT-SILENT, AC-BOOT-HANDOFF, HW-21, HW-22)

#### Scenario: Cold boot
- **WHEN** the client is powered on with the TV on and nothing touched
- **THEN** the MoonlightOS logo is followed directly by the Moonlight menu, and the menu is there within 60 seconds of power-on (AC-KIOSK-BOOT)

### Requirement: Kiosk start leaves the boot logo on screen
The kiosk SHALL NOT switch tty1 back to text mode when it starts, unless `kiosk_tty_reset` is set
to true. The fallback login prompts on tty1 SHALL stay usable either way.
[LOCAL] for the unit, [HW] for the screen (AC-BOOT-HANDOFF, AC-BOOT-FALLBACK)

#### Scenario: Default kiosk unit
- **WHEN** the kiosk unit is rendered with the default settings
- **THEN** it has `TTYReset=no` and still has `TTYPath=/dev/tty1`

#### Scenario: Login prompt after the kiosk
- **WHEN** maintenance mode is turned on, or the kiosk hits its start limit
- **THEN** tty1 shows a login prompt on the TV and typed characters are visible
