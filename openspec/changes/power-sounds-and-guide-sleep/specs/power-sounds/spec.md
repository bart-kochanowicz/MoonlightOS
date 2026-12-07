# Spec Delta

## Purpose

Audible feedback from the client's own internal speaker when it wakes, boots and goes to sleep, so
it behaves like a console even before the TV shows a picture.

## ADDED Requirements

### Requirement: Wake sound after resume
After every resume from suspend, hibernate or hybrid sleep, the client SHALL play the wake sound on
its internal speaker within 1 s of waking, whatever woke it. [HW] (AC-POWER-SOUND-WAKE)

#### Scenario: Woken by the controller
- **WHEN** the client is suspended and the controller is switched on
- **THEN** the wake sound plays from the internal speaker within 1 s, before the Moonlight menu is back

#### Scenario: Woken by the power button
- **WHEN** the client is suspended and the power button is pressed
- **THEN** the wake sound plays from the internal speaker within 1 s

### Requirement: Wake sound at boot
When `power_wake_sound_on_boot` is true (the default), the client SHALL also play the wake sound once
during boot. [HW] (AC-POWER-SOUND-WAKE)

#### Scenario: Cold boot
- **WHEN** the client is switched on from power-off and `power_wake_sound_on_boot` is true
- **THEN** the wake sound plays once during boot

#### Scenario: Boot sound turned off
- **WHEN** `power_wake_sound_on_boot` is false and the playbook has run
- **THEN** the wake sound unit is not wanted by `multi-user.target`, and it still runs after resume

### Requirement: Sleep sound before suspend
Before every suspend, hibernate or hybrid sleep, the client SHALL play a sleep sound that is
distinct from the wake sound, and SHALL NOT delay the suspend by more than 2 s. [HW]
(AC-POWER-SOUND-SLEEP)

#### Scenario: Pad sleep
- **WHEN** the sleep helper suspends the client after the controller has been off
- **THEN** the sleep sound plays, and then the client suspends

#### Scenario: Manual suspend
- **WHEN** the operator runs `systemctl suspend`
- **THEN** the sleep sound plays before the client suspends

### Requirement: Sounds never block power transitions
A failure to play a sound (missing device, busy device, muted mixer control that does not exist)
SHALL NOT stop or fail the suspend, the resume or the boot, and SHALL be logged in the unit's
journal. [LOCAL] for the unit configuration, [HW] for the behaviour

#### Scenario: Wrong sound device
- **WHEN** the configured sound device does not exist and the client suspends and resumes
- **THEN** the client suspends and resumes as usual, and the sound unit's journal shows the error

### Requirement: Sound settings
The sound card, the device, the mixer levels applied before each sound, and each sound on its own
SHALL be settings of the `power` role, overridable in `group_vars`. Turning a sound off SHALL leave
the other sound and all power behaviour unchanged. [LOCAL]

#### Scenario: Sleep sound turned off
- **WHEN** `power_sleep_sound_enabled` is false and the playbook runs
- **THEN** the sleep sound unit is disabled, and the wake sound and pad sleep still work

#### Scenario: Mixer left alone
- **WHEN** the mixer setting is an empty list
- **THEN** the sound units do not change any mixer control
