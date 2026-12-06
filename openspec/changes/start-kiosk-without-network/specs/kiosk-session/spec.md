# Spec Delta

## MODIFIED Requirements

### Requirement: Boot into Moonlight
On power-on the client SHALL show the Moonlight menu on the TV without any input, within 60 seconds,
whether or not the network is up. The kiosk SHALL NOT wait for the network to be online before
starting. [LOCAL] for the unit, [HW] for the timing (AC-KIOSK-BOOT, AC-KIOSK-BOOT-OFFLINE)

#### Scenario: Cold boot
- **WHEN** the client is powered on with the TV on and nothing else touched
- **THEN** the Moonlight menu is on the TV within 60 seconds of power-on

#### Scenario: Cold boot without network
- **WHEN** the client is powered on with its network cable unplugged
- **THEN** the Moonlight menu is on the TV within 60 seconds of power-on
- **AND** after the cable is plugged in, paired hosts become reachable from the menu without restarting Moonlight

#### Scenario: Rendered unit
- **WHEN** the kiosk unit is rendered for any session type
- **THEN** it neither wants nor is ordered after `network-online.target`
