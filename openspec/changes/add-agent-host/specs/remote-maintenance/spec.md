# Spec Delta

## ADDED Requirements

### Requirement: SSH changes undo themselves
When a playbook run changes who may log in over SSH or how, it SHALL first schedule the return to the
previous configuration, and SHALL cancel that only after a new login with the new configuration has
succeeded. [LOCAL] for the order of the steps, [HW] for the behaviour

#### Scenario: New configuration works
- **WHEN** a run changes the SSH configuration and a new login succeeds
- **THEN** the new configuration stays, and a second run reports `changed=0`

#### Scenario: Administrator locked out
- **WHEN** a run writes a configuration that refuses the administrator
- **THEN** the run fails, and within 5 minutes the previous configuration is active again without anyone at the machine

#### Scenario: Connection lost during the run
- **WHEN** the VPN drops between the change and the new login
- **THEN** the previous configuration returns within 5 minutes, and the next run applies the change again

## MODIFIED Requirements

### Requirement: SSH independent of the kiosk
SSH SHALL be enabled and running whatever state the kiosk is in. Only users on an explicit list SHALL be
able to log in: the administrator, and on an agent host the agent user. Root, the kiosk user and every
other account SHALL be refused. Password and keyboard-interactive logins SHALL be refused; an inventory
setting MAY allow passwords again. A run SHALL fail before it changes anything if the administrator is not
on the list or has no authorised key while passwords are off. [LOCAL] for the configuration, [HW] for
access (AC-SKY-SSH-KEYS)

#### Scenario: Kiosk account over SSH
- **WHEN** anyone tries to log in over SSH as the kiosk user or as root
- **THEN** the login is refused

#### Scenario: Password login
- **WHEN** the administrator tries to log in over SSH with a password and without a key
- **THEN** the login is refused

#### Scenario: Administrator without a key
- **WHEN** the playbook runs with password logins off and the administrator has no authorised key on the machine
- **THEN** the run fails before the SSH configuration changes, and the message says to install a key first

#### Scenario: Invalid SSH configuration
- **WHEN** a change would produce an SSH configuration that `sshd -t` rejects
- **THEN** the run fails and the existing SSH configuration stays in place
