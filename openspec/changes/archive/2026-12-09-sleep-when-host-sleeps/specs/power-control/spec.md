## ADDED Requirements

### Requirement: Sleep when the host goes away during a stream
When a stream ends with a lost connection (Moonlight logs `Connection terminated` with a non-zero
code) and the Sunshine host then does not answer on its HTTP port for `power_host_sleep_wait_sec`
seconds without a break (default 30), the client SHALL bring back the Moonlight menu and suspend,
unless maintenance mode is on, someone is logged in over SSH, or a new stream has started.
[HW] (AC-POWER-HOST-SLEEP)

#### Scenario: Host put to sleep from the stream
- **WHEN** the operator chooses "Sleep" in Steam Big Picture on the host during a stream
- **THEN** about `power_host_sleep_wait_sec` seconds after Moonlight reports the lost connection, the client shows the menu, plays the power sound, sends the sleep event and suspends, and `journalctl -t moonlightos-host-sleep` says the host stopped answering

#### Scenario: Stream ended on purpose
- **WHEN** the operator quits the stream with the controller, or the app on the host closes
- **THEN** the client stays awake and shows the menu as before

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
