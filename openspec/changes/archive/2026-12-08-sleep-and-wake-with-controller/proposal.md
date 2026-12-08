# Proposal

## Why

The client should behave like a console: switching the controller on wakes it, switching the
controller off puts it to sleep. A manual test on the M720q (2026-12-07) showed that this works with
the GameSir 2.4 GHz receiver, even though the receiver does not declare USB remote wakeup:

- The receiver re-enumerates with a different product ID when the pad is switched on (`3537:2106` idle,
  `3537:1040` with the pad on). With `power/wakeup` enabled on the USB root hub, that port change wakes
  the client from S3 (`mem_sleep` offers `deep`).
- The client resumed in about 1 s, the pad came back as `GameSir Nova Lite` on `xpad`, the Sunshine host
  was online again about 9 s later, and the kiosk was not restarted. A stream after resume played 4K60
  HEVC with sound and the controller.
- Switching the pad off while the client sleeps also wakes it. Suspending only after the pad has been
  switched off avoids that: the receiver is already idle, so nothing changes on the port until the pad
  is switched on again.

Without this, the client stays on all day, and waking it needs the keyboard or the power button.

## What Changes

- A new `power` role, applied after `kiosk`:
  - A udev rule enables `power/wakeup` on every USB root hub, so a receiver changing state wakes the
    client.
  - A udev rule starts `moonlightos-pad-sleep.service` when the configured controller (vendor and
    product ID while the pad is on) disappears.
  - The service waits until the controller has been gone for a grace period without a break (default
    15 minutes; the client uses little power, so there is no hurry), and then suspends the client only
    if no stream is running, maintenance mode is off and nobody is logged in over SSH. It logs why it
    suspends or not.
- `group_vars` gets the controller's USB ID (`3537:1040`) and a switch to turn pad sleep off.
- New acceptance criteria AC-POWER-PAD-WAKE, AC-POWER-PAD-SLEEP and AC-POWER-RESUME in
  `docs/implementation-plan.md`; phase 3 items 1 and 2 record the measurements.

Phase: **phase 3** (power and TV control) in `docs/implementation-plan.md`.

Out of scope:

- Turning the LG TV on or off and selecting its input (Home Assistant, later).
- Wake-on-LAN of the Sunshine host, and Wake-on-LAN of the client.
- Suspending after idle time in the menu while the pad stays on.
- Other controllers. The ID is a setting, but only the GameSir receiver is tested.

## Capabilities

### New Capabilities

- `power-control`: when the client sleeps and wakes, and what guards a suspend.

### Modified Capabilities

None.

## Impact

- New `ansible/roles/power/` (udev rules, a oneshot unit, a helper script), `ansible/site.yml`,
  `group_vars/moonlight_clients.yml`, `scripts/validate.sh` render test if templates are added,
  `README.md`, `docs/implementation-plan.md`, `docs/troubleshooting.md`.
- Any USB device that changes state (unplugging a USB stick, the keyboard receiver) can wake the client.
- [HW] checks: pad on wakes the client to the menu; pad off suspends it after the grace period; it does
  not suspend during a stream, in maintenance mode, or with an SSH session open; the receiver unplugged
  and plugged in again within the grace period does not suspend it.
