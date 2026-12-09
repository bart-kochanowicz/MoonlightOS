# Proposal

## Why

The client and the Sunshine PC now sleep together from the controller: a Home hold puts the client
to sleep, and Home Assistant then turns the TV off and puts the PC to sleep. The other direction is
missing. Choosing "Sleep" (or "Shut down") in Steam Big Picture on the PC leaves the client awake on
Moonlight's "Connection terminated" dialog, with the TV on, until someone switches the pad off and
the 15-minute grace period runs out. The owner wants one action at the PC end to put the whole setup
to sleep too (2026-12-09).

## What Changes

- **Sleep when the host goes away**: when a stream ends with a lost connection (Moonlight logs
  `Connection terminated: <code>` with a code other than 0), the client probes the Sunshine host's
  HTTP port (TCP 47989). If the host does not answer for 30 s without a break, the client restarts
  the kiosk to the Moonlight menu, which clears the error dialog, and suspends. The suspend is the
  normal one: the sleep sound plays and the `sleep` event goes to Home Assistant, which turns the TV
  off. The pad is not told anything; it switches itself off once its receiver goes quiet (to be
  confirmed on the hardware).
- **Normal ends do not suspend**: quitting the stream with the controller, the app closing on the host
  (a graceful termination, code 0), or a lost stream whose host still answers (a network hiccup, an
  encoder error) leave the client awake as today.
- **Only after a stream**: a host that is off while the menu is shown does not suspend the client;
  pad sleep covers that case.
- **Guards**: maintenance mode and an open SSH session keep the client awake, as for pad sleep. A new
  stream started during the wait stops it.
- Settings in the `power` role: `power_host_sleep_enabled` (default `true`) and
  `power_host_sleep_wait_sec` (default 30). The helper uses the host from `kiosk_sunshine_host`;
  without a host it is not installed.
- New acceptance criterion AC-POWER-HOST-SLEEP in `docs/implementation-plan.md`.

Out of scope: telling the PC's sleep to the client through Home Assistant (Home Assistant cannot reach
the client, and it would need a listener or SSH access there), telling a sleep from a restart or a
shutdown apart (all three look the same to the client), and switching the pad off.

Phase: **phase 3** (power and TV control) in `docs/implementation-plan.md`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `power-control`: new requirement "Sleep when the host goes away during a stream".

## Impact

- New helper `ansible/roles/power/files/host-sleep` (Python standard library), unit
  `moonlightos-host-sleep.service`, settings, asserts and an entry in `power_optional_units`.
- New `ansible/tests/test-host-sleep.py`, run by `scripts/validate.sh`; render checks for the unit.
- `docs/implementation-plan.md`, `README.md`, `docs/troubleshooting.md`.
- [HW] checks:
  - "Sleep" in Big Picture: the client suspends about 30 s after the stream is lost, the TV goes off,
    and the pad switches itself off.
  - The next pad wake brings everything back.
  - Quitting the stream, or closing Big Picture, keeps the client awake.
  - A restart of the PC during a stream suspends the client (accepted).
  - A short network-cable pull (under 30 s) keeps the client awake.
