# Proposal

## Why

The kiosk unit has `Wants=network-online.target` and `After=network-online.target`. When the client
boots without a network link (cable out, switch rebooting, DHCP slow), the kiosk waits for Debian's
wait-online service to give up, which can take minutes, and the TV stays black. Moonlight does not need
the network to show its menu, and it already handles offline hosts.

## What Changes

- The kiosk unit no longer pulls in or waits for `network-online.target`. It still starts after logind,
  user sessions, sound and the tty1 getty, as before.
- A new acceptance criterion, AC-KIOSK-BOOT-OFFLINE: cold boot with the network cable unplugged reaches
  the Moonlight menu within the same 60 seconds as AC-KIOSK-BOOT, and hosts become reachable after the
  cable is plugged in.
- The offline template test asserts that the rendered unit does not reference `network-online.target`.

Phase: **phase 2** (autostart and supervision) in `docs/implementation-plan.md`.

Out of scope:

- How fast the network comes up when the cable is connected, and whether the client should wait for it
  at all for other services. Only the kiosk's dependency changes.
- Wake-on-LAN and suspend (phase 3).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kiosk-session`: "Boot into Moonlight" also holds when the network is down at boot.

## Impact

- `ansible/roles/kiosk/templates/moonlight-kiosk.service.j2`, `ansible/tests/render-case.yml`,
  `docs/implementation-plan.md`.
- The next playbook run changes the unit file, reloads systemd and restarts the kiosk once.
- [HW] checks: AC-KIOSK-BOOT-OFFLINE (new), and AC-KIOSK-BOOT repeated with the network up to confirm
  nothing regressed.
