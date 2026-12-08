# Spec Delta

## ADDED Requirements

### Requirement: Start app after boot and resume
When a start host and app are configured, the kiosk SHALL start streaming that app once per boot
and once after every resume, as soon as the host answers, with no input. Until then the Moonlight
menu SHALL stay on screen as without a start app. [HW] (AC-KIOSK-START-APP)

#### Scenario: Cold boot, host awake
- **WHEN** the client boots, the host is awake and paired, and the app is `Steam Big Picture`
- **THEN** the menu appears, and then Big Picture streams on the TV within 60 s of power-on

#### Scenario: Pad wake, host asleep
- **WHEN** the client and the host sleep, a host MAC is configured, and the pad is switched on
- **THEN** the menu comes back, the host wakes, and the app streams once the host answers (AC-KIOSK-START-APP-WAKE)

#### Scenario: Not configured
- **WHEN** no start host is set
- **THEN** the kiosk shows the menu after boot and resume exactly as before, and nothing waits for a host

### Requirement: Wait for the host and wake it
Before starting the app, the client SHALL wait for its network link and then for the host's
Sunshine port, up to a configured time. When a host MAC is configured, it SHALL send Wake-on-LAN
packets to the host's address during the wait. If the host does not answer in time, the menu
SHALL stay and the attempt SHALL end. [HW]

#### Scenario: Host never answers
- **WHEN** the host stays off for longer than the wait time
- **THEN** the menu stays on screen, the kiosk is not restarted, and the journal says the host did not answer

#### Scenario: No MAC configured
- **WHEN** the host MAC is empty and the host is asleep
- **THEN** the client sends no Wake-on-LAN packets and starts the app only if something else wakes the host within the wait time

### Requirement: Start app never interrupts the user
The client SHALL NOT start the app while a stream is running, while maintenance mode is on, or
while the kiosk is stopped (for example during pairing). These SHALL be checked again right
before the kiosk switches to the app. [HW] for the behaviour, [LOCAL] for the unit configuration

#### Scenario: Stream started by hand during the wait
- **WHEN** the user starts a stream from the menu while the client still waits for the host
- **THEN** that stream is not cut off, and the start app is skipped for this wake

#### Scenario: Maintenance mode
- **WHEN** maintenance mode is on and the client resumes
- **THEN** the kiosk stays stopped and no app is started

### Requirement: Menu after the start app ends
When the start app's stream ends for any reason, or Moonlight cannot start it (host refused, app
not found, not paired), the kiosk SHALL show the Moonlight menu. It SHALL NOT start the app again
until the next boot or resume. A kiosk restart after a crash SHALL show the menu. [HW]

#### Scenario: Quit from the controller
- **WHEN** the user ends the start app's stream with Start+Select+LB+RB
- **THEN** the Moonlight menu appears and the app is not started again

#### Scenario: App name wrong
- **WHEN** the configured app does not exist on the host
- **THEN** Moonlight shows its error, and once it is closed, the menu appears and stays

#### Scenario: Connection lost during the start app
- **WHEN** the host goes to sleep or the network drops during the start app's stream, and Moonlight shows "Connection terminated"
- **THEN** the menu appears once the dialog is closed, or at the latest right after the next resume, before the client waits for the host

### Requirement: Start app settings
The start host (address or DNS name, set per host), the app name, the optional host MAC, the wait
time, and switches for boot and resume SHALL be settings of the `kiosk` role. Invalid values SHALL
stop the playbook at the role's checks. Pairing through `moonlightos-pair` SHALL work unchanged.
[LOCAL]

#### Scenario: Only boot
- **WHEN** the start host is set, starting at boot is on and starting on resume is off
- **THEN** the app starts after boot, and after a resume the menu stays

#### Scenario: Invalid MAC
- **WHEN** the host MAC is not six hex byte pairs
- **THEN** the playbook stops at the role's checks before changing the client
