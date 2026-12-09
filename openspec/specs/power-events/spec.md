# power-events Specification

## Purpose
The client announces its power transitions to the home network, so a home automation system can
switch on the TV, pick its input and wake the streaming host when the client wakes, and react when
it goes to sleep. Optionally, the client wakes the TV itself.

## Requirements

### Requirement: Wake event after resume and at boot
When a power event URL is configured and wake events are on, the client SHALL send one wake event
to that URL after every resume from suspend, hibernate or hybrid sleep, whatever woke it, and once
per boot. It SHALL keep trying while the network comes back, up to the configured retry window,
and SHALL stop after the first accepted request. [HW] (AC-POWER-NOTIFY)

#### Scenario: Woken by the controller
- **WHEN** the client is suspended, the URL is set and the controller is switched on
- **THEN** the receiver of the URL gets one wake event within 15 s of the wake

#### Scenario: Cold boot
- **WHEN** the client boots from power-off and the URL is set
- **THEN** the receiver gets one wake event once the network is up

#### Scenario: Network slow to come back
- **WHEN** the network link comes up a few seconds after the resume
- **THEN** the client retries until the request is accepted and sends no further wake event for this resume

#### Scenario: Receiver unreachable
- **WHEN** the receiver does not answer within the retry window
- **THEN** the client gives up, logs the failure, and the kiosk and the next suspend are unaffected

### Requirement: Sleep event before suspend and power-off
When a power event URL is configured and sleep events are on, the client SHALL send one sleep event
before every suspend, hibernate or hybrid sleep and before every power-off or halt. It SHALL make a
single attempt and SHALL NOT delay the transition by more than 3 s. A reboot SHALL send no
event. [HW] (AC-POWER-NOTIFY)

#### Scenario: Pad sleep or Home hold
- **WHEN** the client suspends after the controller went off, or after a Home-button hold
- **THEN** the receiver gets one sleep event before the client is asleep

#### Scenario: Power-off
- **WHEN** the operator runs `systemctl poweroff`
- **THEN** the receiver gets one sleep event before the network goes down

#### Scenario: Reboot
- **WHEN** the operator runs `systemctl reboot`
- **THEN** no sleep event is sent, and the wake event after the boot is

#### Scenario: Receiver unreachable before suspend
- **WHEN** the receiver does not answer before a suspend
- **THEN** the client suspends no more than 3 s later than without the event, and the failure is logged

### Requirement: Event request format
Each event SHALL be an HTTP POST to the configured URL with a JSON body holding `event` (`wake` or
`sleep`). HTTPS URLs SHALL be checked against the system certificate store. Any 2xx answer SHALL
count as accepted; any other answer or a network error SHALL count as a failure. [LOCAL]

#### Scenario: Wake request
- **WHEN** the client sends a wake event
- **THEN** the request is `POST <url>` with `Content-Type: application/json` and the body `{"event": "wake"}`

#### Scenario: Certificate not trusted
- **WHEN** the URL is HTTPS and the server's certificate does not verify
- **THEN** the event counts as failed and is logged, and no unverified request is sent

### Requirement: Wake the TV with a magic packet
When a TV MAC address is configured, the client SHALL send a Wake-on-LAN magic packet for that
address as a broadcast on its own network after every resume and once per boot, as soon as its
network link is up, independently of the webhook. It SHALL NOT send one before suspend or
power-off. [HW] (AC-POWER-TV-WAKE)

#### Scenario: TV in standby
- **WHEN** the TV is in standby with network wake on, and the client is woken by the controller
- **THEN** the TV switches on within 10 s of the wake

#### Scenario: No MAC configured
- **WHEN** the TV MAC setting is empty
- **THEN** the client sends no magic packet

### Requirement: Events never block power transitions
A failure to send an event or a magic packet (no network, name not resolved, refused, timed out,
bad answer) SHALL NOT stop or fail the resume, the boot, the suspend or the power-off, and SHALL
be logged in the journal under one identifier. [LOCAL] for the unit configuration, [HW] for the
behaviour

#### Scenario: No network at all
- **WHEN** the network cable is unplugged and the client suspends and resumes
- **THEN** the client suspends and resumes as usual, and the journal shows the failed events

### Requirement: Power event secret kept private
The power event URL SHALL be treated as a secret: it SHALL NOT be stored in the repository, SHALL
be readable only by root on the client, and SHALL NOT appear in Ansible output or in the journal.
[LOCAL] for the repository and the role, [HW] for the client

#### Scenario: Playbook run
- **WHEN** the playbook writes or changes the URL on the client
- **THEN** the task output shows no URL, and the file holding it is owned by root with mode 0600

#### Scenario: Failed request logged
- **WHEN** an event fails and is logged
- **THEN** the log line names the event and the error, but not the URL path

### Requirement: Power event settings
The URL (empty means off), the switches for wake and sleep events, the retry window after resume,
and the TV MAC (empty means off) SHALL be settings of the `power` role, with the URL and the MAC set
per host. With the URL and the MAC empty, the role SHALL install nothing that sends events. [LOCAL]

#### Scenario: Not configured
- **WHEN** the URL and the TV MAC are empty and the playbook runs
- **THEN** no power event units are installed or enabled, and existing ones are removed

#### Scenario: Only the TV MAC set
- **WHEN** the URL is empty and the TV MAC is set
- **THEN** the client sends magic packets on wake and boot, and no webhook requests

#### Scenario: Invalid setting
- **WHEN** the URL is not an `http://` or `https://` URL, or the MAC is not six hex byte pairs
- **THEN** the playbook stops at the role's checks before changing the client
