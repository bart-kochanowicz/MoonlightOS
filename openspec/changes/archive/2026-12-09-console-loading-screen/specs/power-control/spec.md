## MODIFIED Requirements

### Requirement: Sleep right away after a Home-button hold
When the Home button of the configured controller has been held for at least `power_guide_hold_sec`
seconds (default 3) and the controller is gone within 15 s after that, the client SHALL suspend
without waiting for the grace period, as soon as neither maintenance mode nor an SSH session blocks
it. A running stream SHALL NOT block it: the client SHALL first end the stream, which brings back the
Moonlight menu, or the loading screen when a start app is configured, and then suspend.
[HW] (AC-POWER-GUIDE-SLEEP)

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
