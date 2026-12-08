# Spec Delta

## Purpose

Defines how the client goes to sleep and wakes up with the controller: it wakes when the pad is
switched on, suspends when the pad has been off for a while or right after a Home-button hold, and
never suspends while it is in use.

## ADDED Requirements

### Requirement: Wake with the controller
Every USB root hub SHALL have wakeup enabled, so that switching the controller on while the client
sleeps wakes it, and the kiosk menu SHALL come back without a kiosk restart. [LOCAL] for the
configuration, [HW] for the behaviour (AC-POWER-PAD-WAKE)

#### Scenario: Pad switched on during sleep
- **WHEN** the client is suspended and the controller is switched on
- **THEN** the client wakes, the Moonlight menu is on the screen, and the controller moves the focus

#### Scenario: After a reboot
- **WHEN** the client boots
- **THEN** `/sys/bus/usb/devices/usb*/power/wakeup` reads `enabled` for every root hub

### Requirement: Sleep when the controller is switched off
When the configured controller has been gone without a break for a grace period (15 minutes unless
`power_pad_sleep_grace_sec` sets another number of seconds), the client SHALL suspend, unless a
stream is running, maintenance mode is on, or someone is logged in over SSH. While one of those holds,
the grace period SHALL NOT run. [HW] (AC-POWER-PAD-SLEEP)

#### Scenario: Pad switched off in the menu
- **WHEN** the controller is switched off while the menu is shown and stays off for the grace period
- **THEN** the client suspends, and `journalctl -t moonlightos-pad-sleep` says it suspended

#### Scenario: Pad back within the grace period
- **WHEN** the controller is switched off, or its receiver unplugged, and is back before the grace period ends
- **THEN** the client stays awake, and the next time the controller is switched off the grace period starts again

#### Scenario: Stream running
- **WHEN** the controller is switched off during a stream
- **THEN** the client stays awake, and the journal says a stream was running

#### Scenario: Maintenance or SSH
- **WHEN** the controller is switched off while maintenance mode is on or an SSH session is open
- **THEN** the client stays awake, and the journal says why

### Requirement: Sleep decisions are logged and can be turned off
Each decision of the sleep helper (counting, blocked and why, suspending, controller back) SHALL be
logged with the identifier `moonlightos-pad-sleep`. Setting `power_pad_sleep_enabled: false` SHALL
remove the trigger, while waking with the controller stays on. [LOCAL]

#### Scenario: Pad sleep turned off
- **WHEN** `power_pad_sleep_enabled` is false and the playbook runs
- **THEN** the udev rule that starts the sleep helper is absent, a countdown that was already running is stopped, and the root hubs still have wakeup enabled

#### Scenario: Reading the decisions
- **WHEN** the operator runs `journalctl -b -t moonlightos-pad-sleep`
- **THEN** every start of the helper shows what it waited for and what it did

### Requirement: Working session after resume
After resume, the display mode, audio output, controller and paired hosts SHALL work as before the
suspend, without restarting the kiosk. [HW] (AC-POWER-RESUME)

#### Scenario: Stream after resume
- **WHEN** the client has resumed and the operator starts a stream from the controller
- **THEN** the stream plays at the configured mode with sound and controller input
