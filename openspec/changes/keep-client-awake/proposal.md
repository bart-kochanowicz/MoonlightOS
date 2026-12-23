# Proposal

## Why

The client is to run around the clock and stay reachable over SSH, later as a development server for
AI agents next to Moonlight. Today it suspends 15 minutes after the controller is switched off
(`pad-sleep`), right after a Home hold (`pad-guide`), and 10 s after the PC goes silent during a
stream (`host-sleep`). The owner is about to travel and asked for this to be applied at once
(2026-12-23), so the change was applied to the client before the proposal was reviewed.

## What Changes

- New setting `power_always_on` in the `power` role: role default `false`, `true` in the inventory.
- While it is true, `sleep.target`, `suspend.target`, `hibernate.target`, `hybrid-sleep.target` and
  `suspend-then-hibernate.target` are masked, a logind drop-in ignores idleness and the sleep keys,
  and pad sleep, Home-button sleep and host-away sleep are off whatever their own switches say.
- Setting it to `false` and running the playbook brings the previous behaviour back.
- Unchanged: the kiosk, console mode, USB wakeup, SSH, the network, power-off, reboot, thermal limits.

Known effects, accepted for now:

- No `sleep` event reaches Home Assistant, so it no longer switches the TV and the PC off that way.
- A PC put to sleep during a stream is woken again: the loading screen sends Wake-on-LAN every 5 s.
  `moonlightos-maintenance on` stops that. A standby state (screen and stream off, client awake) is
  a separate change.

Out of scope: T3 Code, the AI tools, separate users and CPU/RAM limits.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `power-control`: new requirement "Always on".

## Impact

- `ansible/roles/power` (defaults, vars, tasks, handlers), the inventory, render tests, `README.md`
  and `docs/troubleshooting.md`.
