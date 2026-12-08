# Design

## Context

See proposal.md for why. Requirements are in `specs/kiosk-session/spec.md` and
`specs/power-control/spec.md`. The facts below shape the approach.

Moonlight Qt v6.2.0 (`app/cli/startstream.cpp`, `app/backend/computerseeker.cpp`,
`app/backend/nvcomputer.cpp`, read 2026-12-08):

- `moonlight-qt stream <host> <app>` skips the menu. `<host>` is matched by name, address or UUID.
- When the host is known and has a MAC stored, it sends Wake-on-LAN once, at the start, to the
  host's addresses on UDP 9, 47009, 47998, 47999, 48000, 48002 and 48010, and to the local
  broadcast addresses.
- It waits 30 s for the host (`COMPUTER_SEEK_TIMEOUT`) and 10 s for the app (`APP_SEEK_TIMEOUT`).
  Both limits are fixed in the code.
- On failure it shows an error dialog, and Moonlight quits once the dialog is closed. When the
  stream ends, Moonlight quits (`CliStartStreamSegue.qml`). If another app is running on the host,
  it asks whether to quit it.
- `stream` loads the same `main.qml`, Qt platform (EGLFS here) and saved preferences
  (`StreamingPreferences::get()`) as the menu. Only the first view differs
  (`CliStartStreamSegue.qml`, `app/main.cpp`). `pair`, which `moonlightos-pair` already runs on the
  TV, takes the same path.
- `list <host>` has no GUI and prints one app name per line.

Sunshine's default Windows app list (`src_assets/windows/assets/apps.json`, read 2026-12-08) names
the app `Steam Big Picture`. Its `undo` command closes Big Picture only when the app is quit on the
host, not when Moonlight just disconnects (`quitAppAfter` is `false` on this client). So Big
Picture stays open across client sleeps.

The kiosk today:

- `kiosk-session` `exec`s Moonlight, directly (`kms`) or under `cage`, and passes its arguments
  through. `moonlightos-pair` uses this to run `pair`.
- The unit restarts on any exit (`Restart=always`). The kiosk keeps running across suspend, and the
  menu is back right after a resume.
- `pad-sleep` already detects a running stream (`stream_running`): the last of "Starting video
  stream" and "Global video stats" that the kiosk user's `moonlight-qt` wrote to the journal.

The network:

- The host is on another VLAN. From the client's network, TCP 47984, 47989 and 48010 and UDP
  47998-48000 are allowed to it.
- A broadcast does not reach the host. A unicast magic packet reaches it only while the gateway can
  resolve its address, which is why the host needs ARP offload (homelab runbook).

## Goals / Non-Goals

**Goals:**

- No Moonlight error dialog in the normal case "host asleep, takes 20-60 s to wake".
- The menu stays reachable: one automatic start per boot or resume, never a loop.

**Non-Goals:**

- Showing a "waking host" screen. The menu, with the host shown offline, serves that purpose.

## Decisions

**Wait for the host before starting the stream, instead of letting Moonlight wait.** A helper
waits until the host's Sunshine HTTP port (TCP 47989) accepts a connection and only then switches
the kiosk to `stream`. Moonlight then finds the host at once, so its 30 s limit never applies. The
alternative was to start `stream` right after the wake and let Moonlight's own Wake-on-LAN and 30 s
wait do the job. That was rejected for three reasons:

- A host that needs more than 30 s ends in an error dialog that waits for a button press.
- The screen shows a spinner instead of the menu.
- After resume, the network link is often not up yet when Moonlight sends its single packet.

Patching the timeouts in Moonlight was rejected too, because it would be a local patch on a pinned
upstream build.

**The helper sends its own Wake-on-LAN, from a configured MAC.** While it waits, the helper sends a
magic packet to the host's address every 5 s, on UDP 9 and 47998 (only 47998 passes the
firewall). The address is resolved from the start host setting. The MAC is a setting
(`kiosk_start_host_mac`) and is not read from `Moonlight.conf`, because QSettings stores it as an
escaped byte array, which is an internal format. Without a MAC the helper only waits. Home
Assistant (`notify-home-assistant-on-power`) or Moonlight's "Wake PC" can wake the host then.

**One automatic start, through a marker.** The helper creates `/run/moonlightos/kiosk/start-app`
and runs `systemctl try-restart moonlight-kiosk.service`. Without a marker, or with arguments,
`kiosk-session` behaves as today. When it is started without arguments and the marker exists, it
does this:

1. Deletes the marker. A marker older than 2 minutes, or one it cannot delete, is ignored, so a
   leftover never starts the app later and a marker that stays can never cause a loop.
2. Runs `moonlight-qt stream "$MOONLIGHTOS_START_HOST" "$MOONLIGHTOS_START_APP"` without `exec`.
3. Whatever the result, `exec`s the menu.

A crash during the stream restarts the unit without a marker, so the menu appears. Under `cage`,
`kiosk-session` runs itself as cage's client with an internal flag, so both steps happen inside one
compositor. `systemd-tmpfiles` creates `/run/moonlightos/kiosk` at boot, owned by the kiosk user
(mode 0755), so `kiosk-session` can delete the marker that the helper (root) made.
`try-restart` does nothing when the kiosk is stopped, which covers maintenance mode and
`moonlightos-pair`.

Making the stream permanent (start it again whenever it ends) was rejected: the user would never
reach the menu to pick another app, pair or change settings.

**A stale start app goes to the menu at the next wake.** When the start app's stream ends with
an error, for example "Connection terminated" because the host went to sleep, `moonlight-qt stream`
waits for its error dialog to be closed, and `kiosk-session` reaches the menu only then. Seen on the
hardware on 2026-12-08: the dialog stayed through the client's sleep and was on screen after the
next wake until the host answered. So, after its first guard check, the helper looks at the
kiosk's Moonlight process: if its command line is `stream` and no stream is running, it restarts
the kiosk to the menu at once, then waits for the host as usual. That costs one more screen blank,
only after a start app that ended in an error.

**The guards are checked twice.** The helper returns without doing anything if the kiosk is not
active, maintenance mode is on, or a stream is running (the same journal check as `pad-sleep`). It
checks all three at the start and again right before it creates the marker. That way, a stream the
user started by hand from the menu during the wait is never cut off.

**One unit at boot and after resume.** `moonlightos-start-app.service` runs the helper. At boot
it is `WantedBy=multi-user.target` and `After=moonlight-kiosk.service`. After resume it is wanted
by the four sleep targets and ordered after them, like the wake sound. Each case is installed only
when its switch is on. The unit is `Type=exec`, not `oneshot`: a target orders itself after the
units it wants, so a oneshot unit would hold `multi-user.target` for the whole wait. The helper
waits up to `kiosk_start_host_wait_sec` (default 90) for the host, trying TCP every second; there
is no separate link wait, because the host cannot answer before the link is up, and the packets go
out again every 5 s. It measures time on the monotonic clock, which does not count a suspend. If the
client sleeps again during the wait, the next resume finds the unit still active, and the wait goes
on where it was. `RuntimeMaxSec` is the wait time plus 60 s.

At boot, the screen shows the logo, then the menu, then the stream. The boot screen hand-off
(`boot-screen`) and AC-KIOSK-BOOT stay as they are, because the menu still comes first.

**Settings.**

| Setting | Default | Where |
| --- | --- | --- |
| `kiosk_start_host` | `""` (off) | `host_vars`: the address or DNS name Moonlight has the host under |
| `kiosk_start_app` | `""` | `group_vars`: `Steam Big Picture` |
| `kiosk_start_host_mac` | `""` | `host_vars`, optional |
| `kiosk_start_on_boot` / `kiosk_start_on_wake` | `true` | `group_vars` |
| `kiosk_start_host_wait_sec` | `90` | role default |

The feature is on only when both the host and the app are set. Asserts: the host has no spaces or
shell metacharacters, the app name is non-empty when the host is set, the MAC is six hex pairs, and
the wait is at least 10. The host and the app go to `kiosk.env` as `MOONLIGHTOS_START_HOST` and
`MOONLIGHTOS_START_APP`, the app in double quotes (systemd's `EnvironmentFile=` strips them), so
the app name must not contain double quotes, backslashes, `$` or backticks. The kiosk asserts move
to `tasks/validate.yml`, so that the render test checks them too.

## Risks / Trade-offs

- [`moonlight-qt stream` has not been tried on this client] → low risk, because it shares the menu's
  QML engine and EGLFS setup, and `pair` already runs the same way on the TV. [HW] task 5.2 confirms
  it. If it does not draw, the fallback is the menu.
- [The app name must match Sunshine's list exactly] → `moonlight-qt list <host>` prints the names.
  Run it as the kiosk user with `QT_QPA_PLATFORM=offscreen`, so that it does not take the display
  from the running kiosk (documented in troubleshooting). A wrong name gives Moonlight's error, and then the menu.
- [Restarting the kiosk after resume blanks the screen for a few seconds] → it happens only after
  the host answered, so the user sees the menu first and then the stream. Measured in task 5.3.
- [The host needs ARP offload for the packet to arrive after a long sleep] → the same condition as
  for Home Assistant. Without it, the wait ends with the menu.
- [Another app running on the host] → Moonlight asks whether to quit it. That is the expected
  console behaviour, so the dialog is left as it is.

## Migration Plan

Nothing changes until `kiosk_start_host` is set in `host_vars`. To roll back, empty it and run the
playbook: the unit is removed, and `kiosk-session` ignores a marker when the host is empty.
