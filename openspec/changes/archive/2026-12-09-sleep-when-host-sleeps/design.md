# Design

## Context

The kiosk's Moonlight logs under the syslog identifier `kiosk_log_id` (`moonlight-kiosk`).
When the connection drops, Moonlight 6.2.0 calls its connection-terminated callback
(`app/streaming/session.cpp`, `Session::clConnectionTerminated`). That callback logs
`Connection terminated: <code>` for every code. `0` is `ML_ERROR_GRACEFUL_TERMINATION`: the host
closed the session on purpose, for example when the app quit. Any other code is unexpected, and
Moonlight shows its error dialog. A quit from the client (Start+Select+LB+RB) does not go through the
callback. When the host suspends, the stream times out on the client with a non-zero code.

Several pieces already exist:
- `/etc/moonlightos/moonlightos.conf` holds `SUNSHINE_HOST`, `MOONLIGHTOS_SERVICE` and
  `MOONLIGHTOS_LOG_ID`.
- `pad-sleep` (root) has the maintenance and SSH guards, plus the "restart the kiosk to the menu,
  then suspend" step.
- `kiosk-start-app` probes TCP 47989 and decides whether a stream is running from the journal.

## Goals / Non-Goals

**Goals:**
- One long-running, event-driven helper that reacts to a lost stream within seconds, and costs nothing
  otherwise.
- The same suspend path as the other sleeps, so the sleep sound, the sleep event and Home Assistant's
  TV and PC handling apply unchanged.

**Non-Goals:**
- Telling a PC sleep from a restart, a shutdown or a cable pull at the PC.
- Changing pad sleep, the Home hold or the start app.

## Decisions

**Follow Moonlight's journal, not a poll.** `host-sleep` (Python, standard library, root) runs
`journalctl -f -n 0 -o cat SYSLOG_IDENTIFIER=<log id>` and reads its lines. On
`Connection terminated: <code>` with a code other than 0, it starts a probe. A line with
`Starting video stream` cancels a probe in progress. The helper restarts `journalctl` if it exits.
- Rejected: polling the journal every few seconds, as `pad-sleep` does for its guard. That is cheap,
  but it adds a delay, and it has to remember which lines it has already seen across polls.
- Rejected: watching the host only (no stream signal). The client would then sleep whenever the PC
  sleeps on its own power plan while the menu is shown, which the owner did not ask for.

**Probe the host like `kiosk-start-app`.** At each lost stream the helper reads `moonlightos.conf` again, so a host changed by the playbook applies without a restart. It resolves `SUNSHINE_HOST` and tries a TCP connect
to 47989 every 2 s, with a 1 s timeout. A refused connection counts as an answer: the host is up
and only Sunshine is not, which is also what a rebooting PC looks like for a while. The wait is counted on the monotonic clock from the
`Connection terminated` line. Any successful connect ends the probe: "host is back, staying awake".
It sends no Wake-on-LAN, since waking the host would undo what the operator just did.
- Rejected: ICMP ping. The gateway keeps a permanent ARP entry for the PC, so a ping to a sleeping PC
  fails like a timeout, which would work. But ping needs a raw socket or an external `ping` binary,
  and the TCP probe matches what the start app already relies on.

**Guards and the suspend.** Once the wait has run out, the helper checks, in order:
1. maintenance mode (`/etc/moonlightos/maintenance`);
2. an open SSH session: `loginctl`, with the same test as `pad-sleep` (`Remote=yes`, not `closing`).

A new stream needs no separate check. The followed log already carries its `Starting video stream`
line, and that line ends the wait at once.

Before the restart, it also takes any log lines that arrived during the last probe and the guards. A new stream among them ends the wait as well.

If either guard holds, it logs why and gives up until the next lost stream. Otherwise it logs "host
did not answer for N s; suspending", runs `systemctl try-restart <kiosk unit>` (to clear the dialog;
the menu is back after the resume), then `systemctl suspend`. The guards are checked once, at the
end of the wait, not before each probe, so they need no extra state.
- Rejected: suspending without restarting the kiosk. After the resume, `kiosk-start-app` restarts a
  stale start-app dialog itself, but a dialog over the menu (a stream started from the menu) would
  stay.

**Unit and settings.** `moonlightos-host-sleep.service` is `Type=simple`, `Restart=on-failure`, runs
as
root like `moonlightos-pad-sleep.service`, starts after `moonlight-kiosk.service`, and is wanted by
`multi-user.target`. It is one of `power_optional_units`. It is wanted only when
`power_host_sleep_enabled` is true and `kiosk_sunshine_host` is set. `power_host_sleep_wait_sec` is
passed on the command line and asserted to be an integer from 10 to 600.

**Test hooks.** As in `kiosk-start-app`, hidden options exist only for
`ansible/tests/test-host-sleep.py`:
- the `journalctl`, `systemctl` and `loginctl` commands, and the config file;
- the maintenance file;
- the probe port and its interval.

The test feeds journal lines through a stub. A host that is gone is 192.0.2.1, where nothing
answers. A host that is up is 127.0.0.1, with a listener or with a refused port.

## Risks / Trade-offs

- [A PC restart during a stream looks the same as a sleep] → the client suspends. The owner accepted
  this on 2026-12-09. The next pad wake brings everything back, and the start app waits up to 90 s
  for the host.
- [A cable pull or a switch reboot longer than 30 s] → the client suspends. The client cannot reach
  Home Assistant then, so the TV stays on. AC-KIOSK-NETLOSS's 30 s pull is at the limit; its check
  should stay under 30 s, or accept the suspend.
- [Moonlight changes the log line] → the helper does nothing, so no false suspend. The version is
  pinned (6.2.0), and the line is quoted in the design and the test.
- [The pad stays on after the client suspends] → confirmed on 2026-12-09 with the GameSir pad. Its
  receiver (3537:1040) speaks the wired Xbox 360 protocol, which has no power-off command. The
  kernel's `xpad` `auto_poweroff` only covers pads on Microsoft's Xbox 360 wireless receiver, and
  unplugging the GameSir receiver only drops the link. The pad switches itself off after its own
  idle time. Switching it off with the client needs a pad that supports it, which is out of scope.
- [Home Assistant's PC step sees the PC already asleep] → it logs "HASS.Agent is not reporting" and
  does nothing, which is correct.

## Migration Plan

Roll out with the playbook. It installs the helper and enables the unit when a host is set. Rollback:
set `power_host_sleep_enabled: false` and run the playbook, or revert the change.
