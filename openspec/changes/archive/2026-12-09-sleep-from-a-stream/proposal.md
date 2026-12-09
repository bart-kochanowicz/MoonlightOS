# Proposal

## Why

Holding Home until the pad switches itself off is the console's sleep gesture, but a running stream
blocks it (the spec's "Hold during a stream" scenario). Since `start-app-on-wake`, the client streams
Steam Big Picture right after every boot and resume, so a stream is almost always running. In
practice the gesture now only switches the pad off, and the client keeps streaming. Seen on the client
on 2026-12-09. Home Assistant now also puts the Sunshine PC to sleep after the client sleeps (homelab
`moonlight_console` package), so the gesture would put the whole setup to sleep, if it worked.

## What Changes

- A Home-button hold that ends with the pad switching off sleeps the client during a stream too. The
  client first ends the stream by restarting the kiosk to the Moonlight menu, then suspends. After the
  next resume the start app streams again as today, with no "Connection terminated" dialog in between.
- A stream no longer blocks a Home-button request. Maintenance mode and an open SSH session still do.
- Unchanged: a pad that switches itself off (inactivity, battery, no Home hold) during a stream keeps
  the client awake, and the grace period does not run while the stream lasts. A short Home press still
  only reaches the host.
- The pad-sleep helper gets path and command overrides for a new local test with stubs, like
  `kiosk-session` and `kiosk-start-app` have.
- AC-POWER-GUIDE-SLEEP in `docs/implementation-plan.md` changes to match.

Out of scope: quitting the app on the host (Big Picture keeps running; Home Assistant puts the PC to
sleep), any change to wake, to the start app, or to the grace period, and a sleep gesture other than
the Home hold.

Phase: **phase 3** (power and TV control) in `docs/implementation-plan.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `power-control`: the requirement "Sleep right away after a Home-button hold" no longer lets a
  running stream block the request; the client ends the stream and suspends.

## Impact

- `ansible/roles/power/files/pad-sleep` (stream handling for a Home request, test overrides).
- New `ansible/tests/test-pad-sleep.py`, run by `scripts/validate.sh` like the other helper tests.
- `docs/implementation-plan.md` (AC-POWER-GUIDE-SLEEP), `README.md` and `docs/troubleshooting.md`
  where they describe the gesture.
- [HW] checks: a Home hold during a start-app stream and during a stream started from the menu
  suspends the client within 10 s of the pad going off, and the next resume streams the start app.
  A pad that times out during a stream keeps the client awake. A Home hold with an SSH session open
  does not suspend. A short press still reaches Big Picture.
