# Proposal

## Why

With the start app, the client already lands in Steam Big Picture after every boot and wake, but the
Moonlight menu still shows on the way: after the boot logo until the PC answers (up to a minute), and
after every wake, where the menu from before the suspend comes back for about 20 s. The owner says
this breaks the console feel (2026-12-09). The menu should appear only when the operator asks for it
with the controller. While the client waits, it should show the boot logo with a loading animation.

## What Changes

These apply only when a start app is configured (`kiosk_start_host` and `kiosk_start_app`). Without
one, the kiosk behaves exactly as today.

- **Loading screen**: the boot logo with an animated loader under it (Plymouth, the same theme as at
  boot). It shows from power-on, and after every wake, until the start app's stream begins. The
  client no longer starts the Moonlight menu at boot or on resume.
- **Before every suspend** the client stops Moonlight and shows the loading screen, so a wake shows it
  at once. This covers pad sleep, the Home hold, host-away sleep and `systemctl suspend`.
- **Menu only on request**:
  - quitting a stream with Moonlight's combo (Start+Select+LB+RB) opens the menu, as today;
  - the same combo on the loading screen opens the menu, for when the PC will not answer;
  - "Exit" in the menu, or Moonlight crashing there, brings the menu back as today.
- **The PC does not answer**: after the wait (90 s, `kiosk_start_host_wait_sec`), the loading screen
  shows a line of text, "The PC is not answering. Press Start+Select+LB+RB for the menu.", and keeps
  sending Wake-on-LAN. If the PC answers later, the start app starts.
- **The app ends on the PC** (for example "Exit Big Picture"; Moonlight reports a graceful end): the
  loading screen comes back and the app is started again. If the app ends twice within 2 minutes, the
  menu opens instead, so a broken app cannot loop.
- **Moonlight errors** (a lost connection while the PC still answers, a launch failure): Moonlight's
  own dialog shows, as today. Once it is closed, the loading screen comes back and the app is tried
  again; the second error in a row opens the menu.
- **Accepted as is, no patch to Moonlight**: Moonlight's "Starting Steam Big Picture..." screen of a
  few seconds while it connects, and its error dialogs.
- The `kiosk-start-app` helper and its marker are replaced by a supervisor, `kiosk-console` (root),
  that runs the loading screen, waits for the host and tells the kiosk to stream or to show the menu.
  `pad-sleep` and `host-sleep` stop the kiosk instead of restarting it to the menu when the console
  mode is on.
- New acceptance criteria AC-KIOSK-CONSOLE-BOOT, AC-KIOSK-CONSOLE-WAKE and AC-KIOSK-CONSOLE-MENU in
  `docs/implementation-plan.md`.

The defaults above are those the owner accepted on 2026-12-09: text and the menu combo when the PC
does not answer, one restart of the app, Moonlight's own screens kept.

Out of scope: hiding Moonlight's "Starting..." screen or dialogs (would need a Moonlight patch), a
different menu combo, and showing the loading screen without a start app.

Phase: **phase 3** in `docs/implementation-plan.md`, after the start app.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kiosk-session`: the start app requirements change. There is no menu at boot or wake, there is a
  loading screen while waiting, and the menu opens only on request or after repeated ends.
- `boot-screen`: the logo gets a loader and a message line, and Plymouth also shows it after boot as
  the loading screen.
- `power-control`: the Home-hold and host-away sleeps end the stream to the loading screen, not the
  menu, when a start app is configured.

## Impact

- Kiosk role:
  - new `kiosk-console` helper (Python) and units for the supervisor and for the step before every
    suspend;
  - `kiosk-session` modes (stream, menu) and outcome reporting;
  - the kiosk unit is started by the supervisor in console mode;
  - `kiosk-start-app` and `moonlightos-start-app.service` are removed.
- Boot role: loader animation and message callback in `moonlightos.script`; a helper to start
  Plymouth after boot.
- Power role: `pad-sleep` and `host-sleep` stop the kiosk in console mode.
- Tests: helper tests for `kiosk-console`, updated tests for `kiosk-session`, `pad-sleep` and
  `host-sleep`, and render checks.
- Docs: README, troubleshooting, implementation plan.
- [HW] checks:
  - Plymouth shown again after boot and after a resume, then handed to Moonlight (a spike, first);
  - the loading screen at boot and on wake, with no menu;
  - the menu combo in a stream and on the loading screen;
  - the PC off: the message;
  - "Exit Big Picture" once and twice;
  - a launch error;
  - every sleep path ends on the loading screen;
  - maintenance mode and `moonlightos-pair` still work.
