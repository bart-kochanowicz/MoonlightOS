# kiosk-session Specification

## Purpose
Defines the kiosk: the client boots straight into Moonlight Qt full screen on the TV, runs it as an
unprivileged user, brings it back after any exit, and falls back to a login prompt instead of looping
forever when it cannot start.

## Requirements

### Requirement: Boot into Moonlight
On power-on the client SHALL show the Moonlight menu on the TV without any input, within 60 seconds.
[HW] (AC-KIOSK-BOOT)

#### Scenario: Cold boot
- **WHEN** the client is powered on with the TV on and nothing else touched
- **THEN** the Moonlight menu is on the TV within 60 seconds of power-on

### Requirement: Unprivileged kiosk user with a seat session
Moonlight SHALL run as a dedicated user with a locked password and no sudo rights, inside a logind
session that is active on seat0 and tty1. Provisioning SHALL refuse root as the kiosk user.
[LOCAL] for the unit and account, [HW] for the session (AC-KIOSK-USER, HW-08)

#### Scenario: Process owner and session
- **WHEN** the kiosk is running
- **THEN** `ps -o user= -C moonlight-qt` shows `moonlight`, the account is not in the `sudo` group, and `loginctl` shows its session on seat0, tty1, active

#### Scenario: Root configured as kiosk user
- **WHEN** provisioning runs with the kiosk user set to `root`
- **THEN** the kiosk role fails before creating the account or the unit

### Requirement: Session types
The kiosk SHALL support two session types: `kms` (default), where Moonlight draws directly with
DRM/KMS and no compositor runs, and `cage`, where Moonlight is the only client of the cage Wayland
compositor. Any other value SHALL be rejected. [LOCAL] (AC-HW-KMS-OR-CAGE)

#### Scenario: Default session
- **WHEN** no session type is configured
- **THEN** the kiosk environment selects the EGLFS platform with a KMS configuration on the Intel iGPU's DRM device, and the launcher starts Moonlight directly, not under cage

#### Scenario: Cage fallback
- **WHEN** the session type is `cage`
- **THEN** cage is installed and Moonlight is started under it, without the EGLFS settings

#### Scenario: Invalid session type
- **WHEN** the session type is set to any value other than `kms` or `cage`
- **THEN** provisioning fails, and the session launcher exits with code 64 if started with that value

### Requirement: Kiosk display and renderer
Moonlight SHALL run without desktop integration and SHALL use the EGL renderer over VA-API by default.
A setting SHALL switch it to try the DRM plane renderer first. Phase 1 decides the final choice.
[LOCAL] for the setting, [HW] for the choice (AC-HW-RENDERER, AC-HW-DECODER, HW-04)

#### Scenario: Default renderer
- **WHEN** the DRM-renderer preference is off
- **THEN** the kiosk environment sets `GL_IS_SLOW=0` and `HAS_DESKTOP_ENVIRONMENT=0`

#### Scenario: DRM renderer preference
- **WHEN** the DRM-renderer preference is on
- **THEN** the kiosk environment sets `GL_IS_SLOW=1`

### Requirement: Return to the menu after any exit
The kiosk SHALL bring the Moonlight menu back after Moonlight exits for any reason: a crash, quitting
from the UI, or a stream lost to the network. [HW] (AC-KIOSK-CRASH, AC-KIOSK-EXIT, AC-KIOSK-NETLOSS)

#### Scenario: Crash
- **WHEN** `moonlight-qt` is killed with SIGKILL
- **THEN** the menu is back on the TV within 10 seconds and the controller works

#### Scenario: Network loss during a stream
- **WHEN** the client's network cable is unplugged for 30 seconds during a stream
- **THEN** Moonlight shows an error and returns to the menu, and after re-plugging a new stream starts from the controller

### Requirement: Controller ends a stream and survives replugging
Start+Select+LB+RB SHALL end a stream and return to the app grid, and the controller SHALL keep working
after its receiver is unplugged and plugged back, without restarting Moonlight.
[HW] (AC-HW-PAD, AC-KIOSK-DISCONNECT, AC-KIOSK-PAD-REPLUG, HW-10)

#### Scenario: End a stream with the controller
- **WHEN** Start+Select+LB+RB is pressed during a stream, three times in a row
- **THEN** each time the app grid comes back and the controller still navigates it

#### Scenario: Receiver replugged
- **WHEN** the USB receiver is unplugged and plugged back, in the menu or during a stream
- **THEN** the controller works again without a Moonlight restart

### Requirement: Crash-loop fallback to a login prompt
After 5 failed starts within 120 seconds (the systemd start limit), the service SHALL stop retrying and
tty1 SHALL show a normal login prompt, while SSH stays available. [LOCAL] for the unit, [HW] for the
behaviour (AC-KIOSK-CRASHLOOP)

#### Scenario: Broken setting
- **WHEN** a setting makes Moonlight exit right after every start, for example `QT_QPA_PLATFORM=none`
- **THEN** after the start limit the unit is failed, tty1 shows a login prompt, and SSH logins work

### Requirement: Start after the display device exists
The kiosk SHALL NOT start before the configured GPU device node exists and udev has finished setting it
up. It SHALL start without further delay once the node is there, whether or not a display is
connected. If the node never appears, the kiosk SHALL still be started and fail as before, so the
crash-loop fallback to a login prompt still applies. [LOCAL] for the unit, [HW] for the boot
(AC-KIOSK-BOOT-DRM)

#### Scenario: Cold boot with a slow GPU driver
- **WHEN** the client boots and the GPU device node appears after the units the kiosk is otherwise ordered after
- **THEN** the kiosk starts once, after the node appears
- **AND** the kiosk log has no `Could not open DRM device` line and the restart count is 0

#### Scenario: Rendered unit
- **WHEN** the kiosk unit is rendered with the default GPU path
- **THEN** it wants and is ordered after that path's systemd device unit

#### Scenario: GPU never appears
- **WHEN** the configured GPU device node does not appear at all (driver not loaded, wrong path)
- **THEN** each kiosk start waits a bounded time and then fails, and the unit reaches its start limit
- **AND** tty1 shows a login prompt, at the latest about two start-limit intervals after the first start

#### Scenario: Invalid GPU path
- **WHEN** the GPU path setting is not an absolute path under `/dev/`, or has characters other than letters, digits, `/`, `:`, `.`, `_` and `-`
- **THEN** provisioning stops with a message before changing the client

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
With a start app configured, the Moonlight menu SHALL open only on Start+Select+LB+RB (in a
stream or on the loading screen), after the app ends on the host twice within 2 minutes, or after
two failed streams in a row. After one end on the host or one error, the client SHALL show the
loading screen and start the app again. In the menu, "Exit" or a crash SHALL bring the menu back.
[HW] (AC-KIOSK-CONSOLE-MENU)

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
