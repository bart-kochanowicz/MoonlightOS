# Spec Delta

## MODIFIED Requirements

### Requirement: Wake with the controller
Every USB root hub SHALL have wakeup enabled, so that switching the controller on while the client
sleeps wakes it, and the kiosk menu SHALL come back without a kiosk restart. With a start app
configured (`kiosk-session`), the kiosk SHALL then be restarted only to stream that app. [LOCAL] for
the configuration, [HW] for the behaviour (AC-POWER-PAD-WAKE)

#### Scenario: Pad switched on during sleep
- **WHEN** the client is suspended and the controller is switched on
- **THEN** the client wakes, the Moonlight menu is on the screen, and the controller moves the focus

#### Scenario: After a reboot
- **WHEN** the client boots
- **THEN** `/sys/bus/usb/devices/usb*/power/wakeup` reads `enabled` for every root hub

#### Scenario: Pad wake with a start app
- **WHEN** a start app is configured, the client is suspended, and the controller is switched on
- **THEN** the menu comes back without a kiosk restart, and the kiosk restarts only once the host answers, to stream the app

### Requirement: Working session after resume
After resume, the display mode, audio output, controller and paired hosts SHALL work as before the
suspend, without restarting the kiosk. The one restart that a configured start app makes SHALL
leave them working as well. [HW] (AC-POWER-RESUME)

#### Scenario: Stream after resume
- **WHEN** the client has resumed and the operator starts a stream from the controller
- **THEN** the stream plays at the configured mode with sound and controller input

#### Scenario: Start app after resume
- **WHEN** the client has resumed and the kiosk has switched to the start app
- **THEN** the stream plays at the configured mode with sound and controller input
