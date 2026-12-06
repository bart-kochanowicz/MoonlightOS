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
