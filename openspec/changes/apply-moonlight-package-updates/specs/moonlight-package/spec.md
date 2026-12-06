# Spec Delta

## ADDED Requirements

### Requirement: Package changes reach the running kiosk
When the verified package differs from what the client last received, the playbook SHALL install it,
even if its version is unchanged, and SHALL restart the kiosk once at the end of the run unless the
client is in maintenance mode. An unchanged package SHALL cause neither. [LOCAL] for lint and syntax,
[HW] for the behaviour (AC-ANSIBLE-IDEMPOTENT)

#### Scenario: New version
- **WHEN** the operator builds a new Moonlight version, updates the checksum and runs the playbook
- **THEN** the client has the new version installed and the kiosk was restarted once

#### Scenario: Same version, new build
- **WHEN** the package is rebuilt with the same version but different content, and the checksum is updated
- **THEN** the playbook reinstalls it and the kiosk was restarted once

#### Scenario: Unchanged package
- **WHEN** the playbook runs again with the same package
- **THEN** no reinstall happens, the kiosk is not restarted, and the run reports `changed=0`
