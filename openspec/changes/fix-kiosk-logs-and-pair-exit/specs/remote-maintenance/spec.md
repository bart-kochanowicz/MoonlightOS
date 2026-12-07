# Spec Delta

## MODIFIED Requirements

### Requirement: Persistent journal and a quiet console
The system journal SHALL survive reboots, so a failed kiosk start can be inspected over SSH later.
Moonlight's output SHALL be tagged with the identifier `moonlight-kiosk`, because the kiosk process runs
in a logind session scope and not under the kiosk unit. Only critical kernel messages and worse
(console log level 3) SHALL reach the console the kiosk shares. [LOCAL] for the configuration, [HW] for
the log content

#### Scenario: Failure before a reboot
- **WHEN** the kiosk fails, the client reboots, and the operator connects over SSH
- **THEN** `journalctl -b -1 -t moonlight-kiosk` shows the previous boot's Moonlight log, and `journalctl -b -1 -u moonlight-kiosk` shows its starts and stops

#### Scenario: Stream statistics
- **WHEN** a stream ends
- **THEN** `journalctl -b -t moonlight-kiosk` contains its "Global video stats" block

### Requirement: Pairing over SSH
`sudo moonlightos-pair <address> [PIN]` SHALL pair the kiosk user's Moonlight with a Sunshine host
that is not discovered automatically, show the pairing on the TV in the kiosk's session setup, print
the PIN to enter in Sunshine, and start the kiosk again afterwards whether pairing succeeded or not.
It SHALL return on its own as soon as the host is paired or Moonlight reports a wrong PIN, or after a
time limit (10 minutes unless `MOONLIGHTOS_PAIR_TIMEOUT` sets another number of seconds), and SHALL
exit with code 0 only if the host is paired. [HW] (HW-09)

#### Scenario: Host on another VLAN
- **WHEN** the operator runs `sudo moonlightos-pair 198.51.100.10` and enters the printed PIN in the Sunshine web UI
- **THEN** the helper returns by itself with exit code 0, the host is stored as a paired manual host, and the kiosk menu returns on the TV

#### Scenario: Wrong PIN
- **WHEN** the PIN entered in Sunshine is wrong
- **THEN** the helper returns within a few seconds with a non-zero exit code, and the kiosk menu returns on the TV

#### Scenario: No PIN entered
- **WHEN** no PIN is entered in Sunshine before the time limit
- **THEN** the helper returns at the time limit with a non-zero exit code, and the kiosk menu returns on the TV

#### Scenario: Wrong arguments
- **WHEN** the helper runs with no address, or more than two arguments
- **THEN** it prints usage and exits with code 64 without stopping the kiosk
