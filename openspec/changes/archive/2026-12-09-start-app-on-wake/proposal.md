# Proposal

## Why

After a wake the client shows the Moonlight menu. The user then has to pick the host, wait for it
if it is asleep, and start Steam Big Picture. A console goes straight to the game library. Moonlight
Qt can start a stream without the menu (`moonlight-qt stream <host> <app>`), and the host and its
Big Picture app are always the same on this client, so the kiosk can do those steps by itself.

## What Changes

- **Start app**: when a start host and app are configured, the client starts streaming that app,
  for example Steam Big Picture, once per boot and after every resume. It does this only once the
  host answers. It does not do it while a stream is running, in maintenance mode, or while the
  kiosk is stopped (pairing).
- **Wait for the host, and wake it**: until the host answers, the Moonlight menu stays on screen
  as today. The client waits for its own network link, then for the host's Sunshine port, up to a
  configured time (default 90 s). Meanwhile it sends Wake-on-LAN packets to the host's address if a
  host MAC is configured. Home Assistant (`notify-home-assistant-on-power`) can wake the host as
  well. If the host never answers, the menu stays and nothing else happens.
- **Back to the menu**: when the stream ends (quit from the controller, Big Picture closed, network
  lost, host refused), the kiosk shows the normal Moonlight menu. It does not start the app again
  until the next boot or resume. A crash restart also goes to the menu, so a broken start app
  cannot loop.
- Settings in the `kiosk` role: host (address or DNS name, in `host_vars`), app name
  (`group_vars`, `Steam Big Picture`), host MAC (`host_vars`, optional), boot and wake switches,
  host wait time. With no host set, the kiosk behaves exactly as today.
- New acceptance criteria AC-KIOSK-START-APP and AC-KIOSK-START-APP-WAKE in
  `docs/implementation-plan.md`, and [HW] register entries for the time the host needs to answer
  after a wake from sleep, and for `stream` under EGLFS.

Phase: **phase 3** in `docs/implementation-plan.md`. It builds on the existing wake with the
controller (`power-control`) and the kiosk session (`kiosk-session`).

Out of scope:

- Choosing between several hosts or apps, or remembering the last app played.
- Quitting Big Picture on the host when the client sleeps. Sunshine keeps it running, and the next
  wake resumes it.
- Waking the host from outside the home network, and the Home Assistant side.
- Changing Moonlight itself: its 30 s host and 10 s app timeouts are fixed in `startstream.cpp`
  (v6.2.0). Waiting for the host before starting the stream keeps the client clear of them.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kiosk-session`: adds the start app, the wait for the host, waking the host, and the return to
  the menu after the start app ends.
- `power-control`: "Wake with the controller" and "Working session after resume" say the kiosk is
  not restarted after resume. With a start app the kiosk is restarted into the stream once the host
  answers. Both requirements are amended to allow exactly that.

## Impact

- `ansible/roles/kiosk/`:
  - `kiosk-session` starts the app once when a start marker is present, then the menu, in both
    session types.
  - A new helper and a oneshot unit, at boot and after resume: link wait, host wait with
    Wake-on-LAN, guards, the marker, and `systemctl try-restart` of the kiosk.
  - A `tmpfiles.d` entry for the marker directory, settings, asserts and the render test.
- `ansible/inventory/group_vars/moonlight_clients.yml` (app name, switches). Host and MAC go in
  `host_vars`.
- `README.md`, `docs/implementation-plan.md`, `docs/troubleshooting.md`.
- Network: TCP 47989 and UDP 47998 from the client to the host, which the existing Moonlight rules
  already allow.
- [HW] checks:
  - The start app runs at a cold boot and after a pad wake, with the host awake and with the host
    asleep (woken by the client's packet). Record the times.
  - Quitting the stream returns to the menu and does not restart the app.
  - A stream started by hand from the menu during the host wait is not cut off.
  - No start in maintenance mode or during pairing.
  - Host off for longer than the wait: the menu stays.
  - The second playbook run reports `changed=0`.
