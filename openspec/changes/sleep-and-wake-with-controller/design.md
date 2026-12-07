# Design

## Context

See proposal.md. Measured on the M720q (BIOS M1UKT79A, kernel 6.12.118, 2026-12-07):

- `/sys/power/mem_sleep`: `s2idle [deep]`. `/proc/acpi/wakeup`: `XHC S3 enabled`.
- Receiver idle (pad off): `3537:2106`, `bmAttributes 0x80` (no remote wakeup), no
  `power/wakeup` attribute. With the pad on: `3537:1040`, driver `xpad`.
- Root hubs `usb1` and `usb2` had `power/wakeup=disabled`. With `usb1` set to `enabled` by hand:
  pad on during S3 → `Waking up from system sleep state S3`, `usb 1-7: device firmware changed`,
  then `3537:1040` found. Pad off during S3 wakes the client the same way.
- udev properties of the receiver: `SUBSYSTEM=usb`, `DEVTYPE=usb_device`, `PRODUCT=3537/2106/100`.

## Decisions

**Wake through the root hub, not the device.** The receiver has no `power/wakeup` attribute and
declares no remote wakeup, so the only working path is a port change seen by a wake-enabled root hub.
The rule enables it on every root hub (`KERNEL=="usb[0-9]*"`) rather than the one the receiver is on
today, so moving the receiver to another port keeps working. Alternatives:

- Only the receiver's hub: breaks when the receiver moves, and the gain (fewer wake sources) is small.
- Wake-on-LAN from Home Assistant: works without the controller, but needs HA and a button press
  elsewhere; kept for later as a second path.

**Sleep on "controller gone", with a grace period and guards.** The trigger is a udev `remove` event
for the configured `PRODUCT` prefix (`3537/1040/`). `remove` events cannot pull in units through
`SYSTEMD_WANTS`, so the rule runs `systemctl --no-block start moonlightos-pad-sleep.service`. The
service polls every 10 s until the controller has been absent for `power_pad_sleep_grace_sec` without a
break (default 900); if it comes back at any point, the service ends and the next `remove` event starts
the count again. It counts only while all of these hold, and starts the count again whenever one stops holding:

- no USB device with the configured vendor and product ID is present;
- `/etc/moonlightos/maintenance` does not exist;
- no stream is running: `moonlight-qt` has no UDP socket to the Sunshine ports 47998-48010
  (checked with `ss -Hunp`);
- no logind session with `Remote=yes` exists (an SSH login, including an Ansible run).

Each decision is logged under `journalctl -t moonlightos-pad-sleep`. After a resume without the
controller (keyboard, power button) it keeps running and counts again, so the client goes back to sleep
if nobody picks up the pad. Alternatives:

- Suspend right away, or after a short delay: an accidental pad off, or a receiver replug
  (AC-KIOSK-PAD-REPLUG), would put the client to sleep. The client draws only a few watts in the menu,
  so 15 minutes costs little and keeps it ready for a quick return.
- Sleep once and check at the end: a pad switched on and off again during the wait would be judged by
  the first event, so the client could sleep a minute after the last pad off.
- An idle timer in the menu instead of the pad: Moonlight has no idle hook, and it does not solve the
  wake-on-pad-off problem. Possible later, not needed for the console behaviour.

**A new `power` role.** Power handling is its own concern and phase; keeping it out of `kiosk` lets it
be turned off as a whole (`power_pad_sleep_enabled: false`, or skipping the role with tags).

## Risks / Trade-offs

- [Any USB state change wakes the client] → accepted; on this box only the controller and keyboard
  receivers are plugged in.
- [The pad switches itself off after a few minutes without input, mid-menu] → the client then sleeps
  15 minutes later, which matches "nobody is playing". During a stream the guard stops it.
- [Another receiver model does not re-enumerate on pad on] → wake would need Wake-on-LAN or the
  keyboard; the ID setting makes the sleep side configurable, the wake side must be tested per model.
- [Resume breaks something on the TV path, e.g. the DP to HDMI adapter loses the mode] → tested on the
  monitor only; AC-POWER-RESUME must be repeated on the TV.
