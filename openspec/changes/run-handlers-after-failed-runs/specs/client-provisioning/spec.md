# Spec Delta

## ADDED Requirements

### Requirement: Failed runs still apply notified handlers
When a playbook run fails, the handlers notified by tasks that changed something before the failure
SHALL still run, so that a configuration file written in that run is never left unapplied. [LOCAL]
for the configuration, [HW] for the behaviour

#### Scenario: Run fails after the base role
- **WHEN** the base role writes a new SSH drop-in and a later role fails, for example on a missing package checksum
- **THEN** sshd is reloaded before the run ends, and the run still reports the failure

#### Scenario: Next run after a fix
- **WHEN** the cause of the failure is fixed and the playbook runs again
- **THEN** the services configured in the failed run are already using their new configuration
