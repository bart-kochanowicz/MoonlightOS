# Spec Delta

## ADDED Requirements

### Requirement: Sleep right away after a Home-button hold
When the Home button of the configured controller has been held for at least `power_guide_hold_sec`
seconds (default 3) and the controller is gone within 15 s after that, the client SHALL suspend
without waiting for the grace period, as soon as no guard (stream, maintenance mode, SSH session)
blocks it. [HW] (AC-POWER-GUIDE-SLEEP)

#### Scenario: Hold until the pad switches off
- **WHEN** the operator holds Home in the menu until the controller switches itself off
- **THEN** the client plays the sleep sound and suspends within 5 s of the controller going off, and the journal says it was a Home-button request

#### Scenario: Short press
- **WHEN** the operator presses Home for less than `power_guide_hold_sec` seconds
- **THEN** nothing changes: the press reaches Moonlight as usual and no suspend is requested

#### Scenario: Pad switches off by itself
- **WHEN** the controller switches itself off after inactivity, without a Home hold
- **THEN** the normal grace period applies

#### Scenario: Hold during a stream
- **WHEN** the operator holds Home during a stream until the controller switches off
- **THEN** the client stays awake while the stream runs, and the journal says a stream was running

### Requirement: Home-button sleep can be turned off
Setting `power_guide_sleep_enabled: false` SHALL stop the client from watching the Home button,
while pad sleep with the grace period and waking with the controller stay as they are. [LOCAL]

#### Scenario: Turned off
- **WHEN** `power_guide_sleep_enabled` is false and the playbook runs
- **THEN** the udev rule that starts the Home-button watcher is absent, running watchers are stopped, and holding Home only switches the pad off
