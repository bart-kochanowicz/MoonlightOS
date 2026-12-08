# Spec Delta

## ADDED Requirements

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
