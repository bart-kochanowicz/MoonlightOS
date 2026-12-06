# remote-maintenance Specification

## Purpose
Defines how an operator reaches and repairs the client without a keyboard or a desktop: SSH that runs
whatever state the kiosk is in, logs kept across reboots, a maintenance mode, pairing over SSH, and a
read-only diagnostics report.

## Requirements

### Requirement: SSH independent of the kiosk
SSH SHALL be enabled and running whatever state the kiosk is in. Root logins and keyboard-interactive
logins SHALL be refused, and the kiosk user SHALL NOT be able to log in over SSH. Password logins
SHALL stay on unless the operator turns them off. [LOCAL] for the configuration, [HW] for access

#### Scenario: Kiosk account over SSH
- **WHEN** anyone tries to log in over SSH as the kiosk user or as root
- **THEN** the login is refused

#### Scenario: Invalid SSH configuration
- **WHEN** a change would produce an SSH configuration that `sshd -t` rejects
- **THEN** the run fails and the existing SSH configuration stays in place

### Requirement: Persistent journal and a quiet console
The system journal SHALL survive reboots, so a failed kiosk start can be inspected over SSH later.
Only critical kernel messages and worse (console log level 3) SHALL reach the console the kiosk
shares. [LOCAL]

#### Scenario: Failure before a reboot
- **WHEN** the kiosk fails, the client reboots, and the operator connects over SSH
- **THEN** `journalctl -b -1 -u moonlight-kiosk` shows the previous boot's kiosk log

### Requirement: Maintenance mode
`sudo moonlightos-maintenance on` SHALL stop the kiosk, give tty1 a login prompt, and keep the kiosk
stopped across reboots. `off` SHALL clear that state, including a failed start limit, and start the
kiosk. `status` SHALL report the mode. [HW] (AC-KIOSK-REPAIR)

#### Scenario: Enter and reboot
- **WHEN** the operator runs `sudo moonlightos-maintenance on` and then reboots the client
- **THEN** tty1 shows a login prompt after the reboot and the kiosk is not running

#### Scenario: Leave after a crash loop
- **WHEN** the kiosk unit has hit its start limit and the operator runs `sudo moonlightos-maintenance off`
- **THEN** the kiosk starts again and the login prompt on tty1 is replaced by Moonlight

#### Scenario: Not root
- **WHEN** the helper runs without root rights
- **THEN** it exits with an error asking to run it with sudo, and changes nothing

### Requirement: Pairing over SSH
`sudo moonlightos-pair <address> [PIN]` SHALL pair the kiosk user's Moonlight with a Sunshine host
that is not discovered automatically, show the pairing on the TV in the kiosk's session setup, print
the PIN to enter in Sunshine, and start the kiosk again afterwards whether pairing succeeded or not.
[HW] (HW-09)

#### Scenario: Host on another VLAN
- **WHEN** the operator runs `sudo moonlightos-pair 198.51.100.10` and enters the printed PIN in the Sunshine web UI
- **THEN** the host is paired and stored as a manual host, and the kiosk menu returns on the TV

#### Scenario: Wrong arguments
- **WHEN** the helper runs with no address, or more than two arguments
- **THEN** it prints usage and exits with code 64 without stopping the kiosk

### Requirement: Read-only diagnostics report
`sudo moonlightos-diag` SHALL print one plain-text report covering the system, the kiosk service and
mode, Moonlight's log for the current boot, GPU and display, VA-API, audio, input and network, and
SHALL NOT change the system. [LOCAL] for the script, [HW] for the content

#### Scenario: Sunshine reachability
- **WHEN** a Sunshine address is configured for diagnostics
- **THEN** the report shows whether Sunshine's TCP ports 47984, 47989 and 48010 are reachable from the client

#### Scenario: No Sunshine address
- **WHEN** no Sunshine address is configured
- **THEN** the report says the port checks were skipped and still prints every other section
