# power-control Delta

## ADDED Requirements

### Requirement: Always on
While `power_always_on` is true, the client SHALL NOT suspend or hibernate for any reason: the
systemd sleep targets SHALL be masked, logind SHALL ignore idleness and the sleep keys, and pad sleep,
Home-button sleep and host-away sleep SHALL be off whatever their own switches say. Power-off and
reboot SHALL keep working. [LOCAL] for the configuration, [HW] for the behaviour (AC-POWER-ALWAYS-ON)

#### Scenario: Controller off for longer than the grace period
- **WHEN** `power_always_on` is true, the controller has been off for more than `power_pad_sleep_grace_sec` and nobody is logged in
- **THEN** the client is still awake and accepts an SSH login

#### Scenario: Something asks for a suspend
- **WHEN** `power_always_on` is true and a program asks logind for a suspend
- **THEN** logind refuses it, and `CanSuspend` reports `no`

#### Scenario: Turned off again
- **WHEN** `power_always_on` is set to false and the playbook runs
- **THEN** the sleep targets are unmasked, the logind drop-in is absent, and the three sleep switches apply again
