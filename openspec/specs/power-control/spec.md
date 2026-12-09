# power-control Specification

## Purpose
Defines how the client goes to sleep and wakes up with the controller: it wakes when the pad is
switched on, suspends when the pad has been off for a while or right after a Home-button hold, and
never suspends while it is in use.

## Requirements

### Requirement: Wake with the controller
Every USB root hub SHALL have wakeup enabled, so that switching the controller on while the client
sleeps wakes it, and the kiosk menu SHALL come back without a kiosk restart. With a start app
configured (`kiosk-session`), the kiosk SHALL then be restarted only to stream that app. [LOCAL] for
the configuration, [HW] for the behaviour (AC-POWER-PAD-WAKE)

#### Scenario: Pad switched on during sleep
- **WHEN** the client is suspended and the controller is switched on
- **THEN** the client wakes, the Moonlight menu is on the screen, and the controller moves the focus

#### Scenario: After a reboot
- **WHEN** the client boots
- **THEN** `/sys/bus/usb/devices/usb*/power/wakeup` reads `enabled` for every root hub

#### Scenario: Pad wake with a start app
- **WHEN** a start app is configured, the client is suspended, and the controller is switched on
- **THEN** the menu comes back without a kiosk restart, and the kiosk restarts only once the host answers, to stream the app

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
suspend, without restarting the kiosk. The one restart that a configured start app makes SHALL
leave them working as well. [HW] (AC-POWER-RESUME)

#### Scenario: Stream after resume
- **WHEN** the client has resumed and the operator starts a stream from the controller
- **THEN** the stream plays at the configured mode with sound and controller input

#### Scenario: Start app after resume
- **WHEN** the client has resumed and the kiosk has switched to the start app
- **THEN** the stream plays at the configured mode with sound and controller input

### Requirement: Sleep right away after a Home-button hold
When the Home button of the configured controller has been held for at least `power_guide_hold_sec`
seconds (default 3) and the controller is gone within 15 s after that, the client SHALL suspend
without the grace period, unless maintenance mode or an SSH session blocks it. A running stream
SHALL NOT block it: the client SHALL end the stream first (back to the menu, or to the loading
screen with a start app). [HW] (AC-POWER-GUIDE-SLEEP)

#### Scenario: Hold until the pad switches off
- **WHEN** the operator holds Home in the menu until the controller switches itself off
- **THEN** the client plays the power sound and suspends within 5 s of the controller going off, and the journal says it was a Home-button request

#### Scenario: Short press
- **WHEN** the operator presses Home for less than `power_guide_hold_sec` seconds
- **THEN** nothing changes: the press reaches Moonlight as usual and no suspend is requested

#### Scenario: Pad switches off by itself
- **WHEN** the controller switches itself off after inactivity, without a Home hold
- **THEN** the normal grace period applies, and it does not run while a stream is running

#### Scenario: Hold during a stream
- **WHEN** the operator holds Home during a stream until the controller switches off
- **THEN** the client ends the stream, shows the Moonlight menu (or the loading screen with a start app), plays the power sound and suspends within 10 s of the controller going off, and the journal says it ended a stream for a Home-button request

#### Scenario: Next resume after a hold during a stream
- **WHEN** the client resumes after suspending for a Home hold during a stream, with a start app configured
- **THEN** the loading screen shows and the start app streams as after any other resume, and no "Connection terminated" dialog is shown

#### Scenario: Hold with a guard on
- **WHEN** the operator holds Home until the controller switches off while maintenance mode is on or someone is logged in over SSH
- **THEN** the client stays awake, a running stream is not ended, and the journal says what blocked the suspend

### Requirement: Home-button sleep can be turned off
Setting `power_guide_sleep_enabled: false` SHALL stop the client from watching the Home button,
while pad sleep with the grace period and waking with the controller stay as they are. [LOCAL]

#### Scenario: Turned off
- **WHEN** `power_guide_sleep_enabled` is false and the playbook runs
- **THEN** the udev rule that starts the Home-button watcher is absent, running watchers are stopped, and holding Home only switches the pad off

### Requirement: Sleep when the host goes away during a stream
When a stream ends with a lost connection (Moonlight logs `Connection terminated` with a non-zero
code) and the Sunshine host then does not answer on its HTTP port for `power_host_sleep_wait_sec`
seconds without a break (default 30), the client SHALL end the stream (the Moonlight menu, or the
loading screen when a start app is configured) and suspend, unless maintenance mode is on, someone
is logged in over SSH, or a new stream has started. [HW] (AC-POWER-HOST-SLEEP)

#### Scenario: Host put to sleep from the stream
- **WHEN** the operator chooses "Sleep" in Steam Big Picture on the host during a stream
- **THEN** about `power_host_sleep_wait_sec` seconds after Moonlight reports the lost connection, the client shows the menu (or the loading screen with a start app), plays the power sound, sends the sleep event and suspends, and `journalctl -t moonlightos-host-sleep` says the host stopped answering

#### Scenario: Stream ended on purpose
- **WHEN** the operator quits the stream with the controller, or the app on the host closes
- **THEN** the client stays awake and does not suspend

#### Scenario: Host answers again in time
- **WHEN** a stream is lost and the host answers on its HTTP port before `power_host_sleep_wait_sec` seconds have passed
- **THEN** the client stays awake, and the journal says the host is back

#### Scenario: Guard on
- **WHEN** a stream is lost and the host stops answering while maintenance mode is on or someone is logged in over SSH
- **THEN** the client stays awake, and the journal says what kept it awake

#### Scenario: Host off while the menu is shown
- **WHEN** the host goes away while no stream is running
- **THEN** this requirement does nothing; the client sleeps only through pad sleep

### Requirement: Host-away sleep can be turned off
Setting `power_host_sleep_enabled: false`, or leaving the Sunshine host unset, SHALL turn host-away
sleep off. Pad sleep and the Home hold SHALL stay as they are. [LOCAL]

#### Scenario: Turned off
- **WHEN** `power_host_sleep_enabled` is false, or the Sunshine host is not set, and the playbook runs
- **THEN** `moonlightos-host-sleep.service` is not installed or enabled
