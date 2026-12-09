# boot-screen Specification

## Purpose
Defines what the TV shows between the firmware logo and the Moonlight menu, and at power-off: a
quiet boot with the MoonlightOS logo, while the boot menu and every fallback stay reachable.

## Requirements

### Requirement: Hidden boot menu
By default the client SHALL boot the default entry without showing the GRUB menu, after a short
wait (`boot_grub_timeout_sec`, default 2 s) in which Esc, F4 or a held Shift shows the full menu.
When `boot_grub_menu_hidden` is false, the menu SHALL be shown as on a stock Debian system.
[LOCAL] for the configuration, [HW] for the keys (AC-BOOT-MENU, HW-19)

#### Scenario: Boot without input
- **WHEN** the client is powered on and no key is pressed
- **THEN** no GRUB menu is shown and the default entry boots after the configured wait

#### Scenario: Esc during the wait
- **WHEN** Esc is pressed on a USB keyboard during the wait
- **THEN** the GRUB menu is shown with the normal entries and the recovery entries, and waits for input

#### Scenario: Menu shown again
- **WHEN** `boot_grub_menu_hidden` is set to false and the playbook runs
- **THEN** the generated GRUB configuration no longer hides the menu

### Requirement: A hidden menu always has a wait
Provisioning SHALL refuse a hidden menu with a wait below 1 second or above 10 seconds, because a
hidden menu with no wait cannot be reached from the keyboard. [LOCAL]

#### Scenario: Zero wait
- **WHEN** `boot_grub_menu_hidden` is true and `boot_grub_timeout_sec` is 0
- **THEN** the run fails before any boot configuration is changed, with a message naming the setting

### Requirement: Quiet normal boot, verbose recovery
The normal boot entries SHALL start the kernel with the splash enabled and console messages below
error level suppressed. Recovery entries SHALL NOT get these options, so they show the boot text.
[LOCAL] for the kernel line, [HW] for the screen (AC-BOOT-SILENT, AC-BOOT-RESCUE)

#### Scenario: Normal kernel line
- **WHEN** the client has booted the default entry
- **THEN** `/proc/cmdline` contains `quiet`, `splash` and `loglevel=3`

#### Scenario: Recovery entry
- **WHEN** the recovery entry is chosen from the GRUB menu
- **THEN** the kernel line has no `splash`, and kernel and systemd messages are shown on the screen

### Requirement: MoonlightOS logo during boot
When `boot_splash_enabled` is true, the TV SHALL show the MoonlightOS logo, centred on black at the
TV's mode, from early boot until the kiosk takes over, with no kernel or systemd text, cursor or
progress bar. The logo SHALL be original artwork made by a script in the repository.
[LOCAL] for the theme and the image, [HW] for the screen (AC-BOOT-SILENT, HW-20, HW-22)

#### Scenario: Cold boot to the menu
- **WHEN** the client is powered on with the TV on and no key is pressed
- **THEN** after the firmware logo the TV shows the MoonlightOS logo and then the Moonlight menu, with no boot text between them, and the menu is there within 60 seconds of power-on (AC-KIOSK-BOOT)

#### Scenario: Logo reproduced from the script
- **WHEN** the logo script runs with its defaults
- **THEN** it writes the same image as the one the role installs

### Requirement: Logo until the Moonlight menu
When `boot_splash_retain` is true, the logo SHALL stay on screen after the splash ends until
Moonlight draws its first frame, with no black gap and no console text between them.
[HW] (AC-BOOT-HANDOFF, HW-21)

#### Scenario: Hand-off to the kiosk
- **WHEN** the boot reaches the kiosk
- **THEN** the screen goes from the logo straight to the Moonlight menu, with no text or blinking cursor visible

### Requirement: Fallbacks stay visible
The boot screen SHALL NOT hide the text fallbacks: with maintenance mode on, or after the kiosk hits
its start limit, tty1 SHALL show a usable login prompt on the TV, as without the splash.
[HW] (AC-BOOT-FALLBACK, AC-KIOSK-REPAIR, AC-KIOSK-CRASHLOOP)

#### Scenario: Maintenance mode boot
- **WHEN** maintenance mode is on and the client reboots
- **THEN** the logo is followed by a login prompt on tty1, and typing shows the input

#### Scenario: Crash loop
- **WHEN** the kiosk fails at every start until its start limit
- **THEN** the TV shows the login prompt on tty1, not a frozen logo

### Requirement: Rescue without the kiosk
From the GRUB menu, an operator at the machine SHALL be able to get a text boot with a login prompt
on tty1 without the kiosk, by editing the kernel line of the default entry, even when the root
account is locked. [HW] (AC-BOOT-RESCUE)

#### Scenario: Edited kernel line
- **WHEN** the default entry is edited with `e`, `splash`, every `quiet` and `loglevel=3` are removed, `systemd.mask=moonlight-kiosk.service` is added, and it is booted with Ctrl-X
- **THEN** boot text is shown, tty1 offers a login prompt, and the admin user can log in and use sudo

### Requirement: Logo at power-off and reboot
When `boot_splash_enabled` is true, power-off and reboot SHALL show the logo instead of systemd's
shutdown text, and the power sound SHALL still play before power-off. [HW] (AC-BOOT-OFF)

#### Scenario: Power-off
- **WHEN** the client is powered off with `systemctl poweroff` or the power button
- **THEN** the TV shows the logo, the power sound plays, and no shutdown text appears

### Requirement: Boot screen can be switched off
Each part SHALL be switchable on its own. With `boot_splash_enabled` false, the role SHALL remove
the theme and the hand-off setting, restore Plymouth's packaged configuration, and the kernel line
SHALL lose `splash`. A second run with the same settings SHALL report no changes.
[LOCAL] for the files, [HW] for the result (AC-BOOT-REVERT, AC-ANSIBLE-IDEMPOTENT)

#### Scenario: Everything off
- **WHEN** `boot_grub_menu_hidden` and `boot_splash_enabled` are false, the playbook runs and the client reboots
- **THEN** the GRUB menu is shown, the kernel line has no `splash`, `/etc/plymouth/plymouthd.conf` matches the package's checksum again, and the boot looks as it did before this change

#### Scenario: Second run
- **WHEN** the playbook runs a second time with unchanged settings
- **THEN** it reports `changed=0` and neither `update-grub` nor `update-initramfs` runs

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

### Requirement: Logo handed off to Moonlight
When `boot_splash_retain` is true and the kiosk starts, the MoonlightOS logo SHALL stay on screen
until Moonlight's own picture replaces it, with no black frame between them, and Plymouth SHALL
quit only after that or after at most 10 seconds. Without a running kiosk, Plymouth SHALL quit
without that wait. [LOCAL] for the units, [HW] for the screen (AC-BOOT-HANDOFF, HW-21)

#### Scenario: Cold boot
- **WHEN** the client boots to the kiosk with the TV on
- **THEN** the TV goes from the MoonlightOS logo straight to the Moonlight menu, and `journalctl -b -u plymouth-quit` shows the quit after Moonlight took the screen

#### Scenario: Kiosk does not start
- **WHEN** the client boots in maintenance mode
- **THEN** Plymouth quits without waiting for Moonlight and tty1 shows a login prompt

### Requirement: No cursor during boot, a cursor at login prompts
When `boot_splash_enabled` is true, no text cursor SHALL be shown from the end of GRUB's
configuration to the Moonlight menu, and every login prompt on tty1 started after the boot SHALL
show a cursor. [LOCAL] for the configuration, [HW] for the screen (AC-BOOT-SILENT, AC-BOOT-FALLBACK)

#### Scenario: Normal boot
- **WHEN** the client boots the default entry
- **THEN** `/proc/cmdline` contains `vt.global_cursor_default=0` and no blinking cursor is seen before the Moonlight menu

#### Scenario: Prompt after the boot
- **WHEN** a login prompt appears on tty1 after the boot (maintenance mode, crash loop)
- **THEN** it shows a blinking cursor and typed characters

### Requirement: Loader and message on the logo
The boot logo SHALL have a small animated loader under it, and a single line of text below that,
which is empty unless the client has a message to show. With a start app configured, the client
SHALL show this screen again after boot as the loading screen: before every suspend, after every
resume, and whenever it waits for the start app. The hand-off to Moonlight SHALL be the same as at
boot: the picture stays until Moonlight draws its first frame. [HW] (AC-KIOSK-CONSOLE-WAKE)

#### Scenario: Loader at boot
- **WHEN** the client boots with the splash on
- **THEN** the logo shows with the loader moving under it until Moonlight takes over the screen

#### Scenario: Loading screen after a resume
- **WHEN** the client resumes with a start app configured
- **THEN** the logo with the moving loader is the first picture on the TV, and the Moonlight menu from before the suspend never appears

#### Scenario: Message line
- **WHEN** the client asks the loading screen to show a message
- **THEN** the text appears centred under the loader, and it clears when the client sends an empty message

#### Scenario: Splash switched off
- **WHEN** `boot_splash_enabled` is false
- **THEN** no loader and no loading screen are shown; with a start app, the TV stays black, without the menu, until the stream starts
