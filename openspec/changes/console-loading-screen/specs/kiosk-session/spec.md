## MODIFIED Requirements

### Requirement: Start app after boot and resume
When a start host and app are configured, the client SHALL start streaming that app once per boot
and once after every resume, as soon as the host answers, with no input. Until then it SHALL show
the loading screen (the boot logo with its loader) and SHALL NOT show the Moonlight menu.
[HW] (AC-KIOSK-START-APP, AC-KIOSK-CONSOLE-BOOT, AC-KIOSK-CONSOLE-WAKE)

#### Scenario: Cold boot, host awake
- **WHEN** the client boots, the host is awake and paired, and the app is `Steam Big Picture`
- **THEN** the logo with the loader stays on screen until Moonlight connects, Big Picture streams on the TV within 60 s of power-on, and the Moonlight menu never appears

#### Scenario: Pad wake, host asleep
- **WHEN** the client and the host sleep, a host MAC is configured, and the pad is switched on
- **THEN** the loading screen shows right after the wake, the host wakes, and the app streams once the host answers, with no menu in between (AC-KIOSK-START-APP-WAKE)

#### Scenario: Not configured
- **WHEN** no start host is set
- **THEN** the kiosk shows the menu after boot and resume exactly as before, no loading screen is shown after boot, and nothing waits for a host

### Requirement: Wait for the host and wake it
Before starting the app, the client SHALL wait for its network link and then for the host's
Sunshine port. When a host MAC is configured, it SHALL send Wake-on-LAN packets to the host's
address while it waits. If the host has not answered after the configured wait time, the loading
screen SHALL say so and name the menu combo, and the client SHALL keep waiting and start the app if
the host answers later. [HW]

#### Scenario: Host never answers
- **WHEN** the host stays off for longer than the wait time
- **THEN** the loading screen shows "The PC is not answering. Press Start+Select+LB+RB for the menu.", the menu does not open by itself, and the journal says the host did not answer

#### Scenario: Host answers late
- **WHEN** the message is on screen and the host then answers
- **THEN** the app streams as if the host had answered in time

#### Scenario: No MAC configured
- **WHEN** the host MAC is empty and the host is asleep
- **THEN** the client sends no Wake-on-LAN packets and starts the app only if something else wakes the host

### Requirement: Start app never interrupts the user
The client SHALL NOT start the app while the Moonlight menu was opened on request, while
maintenance mode is on, or while pairing runs (`moonlightos-pair`). [HW] for the behaviour,
[LOCAL] for the unit configuration

#### Scenario: Menu opened on request
- **WHEN** the operator opened the menu with the combo and starts or browses something there
- **THEN** the client does not switch to the start app until the next boot or resume

#### Scenario: Stream started by hand during the wait
- **WHEN** the user opens the menu with the combo while the client waits for the host, and starts a stream from it
- **THEN** that stream is not cut off, and the start app is skipped until the next boot or resume

#### Scenario: Maintenance mode
- **WHEN** maintenance mode is on and the client resumes
- **THEN** the kiosk stays stopped, no loading screen is kept on the TV, and no app is started

#### Scenario: Pairing
- **WHEN** `moonlightos-pair` runs
- **THEN** pairing shows its PIN as before, and the start app is tried again only after pairing ends

### Requirement: Menu after the start app ends
With a start app configured, the Moonlight menu SHALL open only when the operator asks for it or
when the app cannot be kept running:
- the stream is quit with Start+Select+LB+RB;
- the same combo is pressed on the loading screen;
- the app ends on the host twice within 2 minutes;
- Moonlight fails to stream it twice in a row.

After a single graceful end on the host, or a single error that Moonlight reports, the client SHALL
show the loading screen and start the app again. Once the menu is open, "Exit" or a crash SHALL
bring the menu back, as without a start app. [HW] (AC-KIOSK-CONSOLE-MENU)

#### Scenario: Quit from the controller
- **WHEN** the user ends the start app's stream with Start+Select+LB+RB
- **THEN** the Moonlight menu appears, and the app is not started again until the next boot or resume

#### Scenario: Combo on the loading screen
- **WHEN** the loading screen is shown and the user presses Start+Select+LB+RB
- **THEN** the Moonlight menu appears within a few seconds and the wait for the host ends

#### Scenario: App closed on the host once
- **WHEN** the start app quits on the host (for example "Exit Big Picture") and Moonlight reports a graceful end
- **THEN** the loading screen shows and the app is started again

#### Scenario: App closed on the host twice
- **WHEN** the start app quits on the host a second time within 2 minutes of the first
- **THEN** the Moonlight menu appears and stays

#### Scenario: Connection lost during the start app
- **WHEN** the host goes to sleep or the network drops during the start app's stream, and Moonlight shows "Connection terminated"
- **THEN** host-away sleep puts the client to sleep if the host stays silent; if the host answers, once the dialog is closed the loading screen shows and the app is tried again

#### Scenario: App name wrong
- **WHEN** the configured app does not exist on the host
- **THEN** Moonlight shows its error; once it is closed, the loading screen shows and the app is tried once more; after the second error the menu appears and stays
