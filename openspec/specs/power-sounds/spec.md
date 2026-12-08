# power-sounds Specification

## Purpose
Audible feedback from the client's own internal speaker at every power transition (boot, wake,
sleep, power-off), so it behaves like a console even before the TV shows a picture.

## Requirements

### Requirement: Power sound at boot and after resume
After every resume from suspend, hibernate or hybrid sleep, whatever woke the client, it SHALL play
the power sound on its internal speaker within 1 s of waking. When `power_sound_on_boot` is true (the
default), it SHALL also play it once during boot. [HW] (AC-POWER-SOUND-WAKE)

#### Scenario: Woken by the controller
- **WHEN** the client is suspended and the controller is switched on
- **THEN** the power sound plays from the internal speaker within 1 s, before the Moonlight menu is back

#### Scenario: Woken by the power button
- **WHEN** the client is suspended and the power button is pressed
- **THEN** the power sound plays from the internal speaker within 1 s

#### Scenario: Cold boot
- **WHEN** the client is switched on from power-off and `power_sound_on_boot` is true
- **THEN** the power sound plays once during boot

### Requirement: Power sound before suspend and power-off
Before every suspend, hibernate or hybrid sleep, and before every power-off or halt, the client
SHALL play the power sound, and SHALL NOT delay the transition by more than 2 s. A reboot SHALL stay
silent. [HW] (AC-POWER-SOUND-SLEEP)

#### Scenario: Pad sleep
- **WHEN** the sleep helper suspends the client after the controller has been off
- **THEN** the power sound plays, and then the client suspends

#### Scenario: Manual suspend
- **WHEN** the operator runs `systemctl suspend`
- **THEN** the power sound plays before the client suspends

#### Scenario: Power-off
- **WHEN** the operator runs `systemctl poweroff`
- **THEN** the power sound plays before the client switches off

#### Scenario: Reboot
- **WHEN** the operator runs `systemctl reboot`
- **THEN** no power sound plays

### Requirement: One sound for every transition
Boot, resume, suspend and power-off SHALL all play the same sound file, so the client has a single
recognisable power sound. [LOCAL]

#### Scenario: Rendered units
- **WHEN** the role's sound units are rendered
- **THEN** every one of them plays the same installed file

### Requirement: Sounds never block power transitions
A failure to play the sound (missing device, busy device, mixer control that does not exist) SHALL
NOT stop or fail the suspend, the resume, the boot or the power-off, and SHALL be logged in the
unit's journal. [LOCAL] for the unit configuration, [HW] for the behaviour

#### Scenario: Wrong sound device
- **WHEN** the configured sound device does not exist and the client suspends and resumes
- **THEN** the client suspends and resumes as usual, and the sound unit's journal shows the error

### Requirement: Sound settings
The sound card, the device, the mixer levels applied before each sound, and the sound for each
transition (`power_sound_on_boot`, `power_sound_on_wake`, `power_sound_on_sleep`,
`power_sound_on_poweroff`) SHALL be settings of the `power` role, overridable in `group_vars`.
Turning one off SHALL leave the others and all power behaviour unchanged. [LOCAL]

#### Scenario: Sleep sound turned off
- **WHEN** `power_sound_on_sleep` is false and the playbook runs
- **THEN** suspends are silent, the sound at boot, after resume and before power-off still plays, and pad sleep still works

#### Scenario: Mixer left alone
- **WHEN** the mixer setting is an empty list
- **THEN** the sound units do not change any mixer control
