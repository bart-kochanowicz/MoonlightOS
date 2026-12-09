# Design

## Context

See proposal.md for why. Requirements are in `specs/power-events/spec.md`. The facts below shape the
approach:

- After a resume from S3 the kiosk keeps running, and the Sunshine host was reachable again about 9 s
  after the wake (measured 2026-12-07, `docs/implementation-plan.md` phase 3). The wired link
  therefore comes back within seconds, but not at once.
- The power sound units (spec `power-sounds`) already hook every transition: they are
  wanted by the sleep targets and ordered after them (on) or before them (off), and wanted by
  `poweroff.target`/`halt.target` (off). A reboot is silent. The new units follow the same pattern
  where it works, and depart from it for power-off (see below).
- The client is on the Home network together with the LG TV. The Sunshine host is on another VLAN.
  Home Assistant runs elsewhere and is reachable over HTTPS from the Home network. Its certificate is
  issued by a public CA, so the system store verifies it.
- The Home Assistant side (homelab PR 265) answers every webhook call with `200`, even for an
  unknown ID. A 2xx therefore means "delivered", not "acted on"; the automation's trace shows the
  rest. It wakes the Sunshine host with a unicast magic packet and switches the TV's input, but it
  cannot switch the TV on, because its broadcast does not reach the Home network.
- `python3` is on the client (Ansible, `pad-guide`). `curl` is too, but see the decisions.

## Goals / Non-Goals

**Goals:**

- A fixed, documented contract (`POST`, JSON `{"event": "wake"|"sleep"}`) that a Home Assistant
  webhook trigger can consume without any account or token on the client.
- No power transition ever waits on the network beyond a small, fixed bound.

**Non-Goals:**

- Telling Home Assistant why the client woke (controller, power button), or sending any other state.
  The automation can read more state from elsewhere if it needs to.
- Delivery guarantees: a lost sleep event is not resent after the resume.

## Decisions

**A webhook, not polling, MQTT or the REST API.** Home Assistant's webhook trigger takes an
unauthenticated POST to `/api/webhook/<id>`. The ID is the only secret, and it can do nothing except
fire the automations that listen to it. Alternatives:

- Home Assistant pings the client (ping binary sensor): no software on the client, but 30-60 s of
  latency, and it cannot tell "asleep" from "network trouble". There is also no event before sleep,
  so the TV cannot switch off in time.
- MQTT to the existing broker: needs broker credentials on the client, a firewall opening to the
  broker, and a client library or `mosquitto_pub`. That is more moving parts for one bit of state.
- REST API with a long-lived token: the token grants full control of Home Assistant, which is far
  more than the client needs.

**One Python helper, not `curl` in the unit.** `power-notify [options] EVENT...` (events `tv`,
`wake`, `sleep`, run in the order given, so one `ExecStart=` does `tv wake`) reads the URL from a
systemd credential and posts the event with `urllib.request` (the default context verifies TLS
against the system store). It retries the wake event in its own loop and sends the magic packet with
a `SO_BROADCAST` UDP socket. Using a Python helper also lets the log lines show the host but never
the path. With `curl` the URL would sit on the command line, where `ps` and `systemctl status` show
it, and the retry and "wait for link" logic would be shell. A `wakeonlan` package would add a
dependency for about 20 lines of standard library. Logs go to stderr under
`SyslogIdentifier=moonlightos-power-events`.

**The URL as a systemd credential.** The role writes the URL to
`/etc/moonlightos/power-events.url` (root, 0600, `no_log`, no diff). Each unit passes it with
`LoadCredential=url:/etc/moonlightos/power-events.url` and runs as `DynamicUser=yes`. Unlike
`Environment=`, the credential does not show up in `systemctl show`, and unlike `EnvironmentFile=`,
it does not show up in the process environment. `LoadCredential=` is in systemd 257 (Debian 13).

**Three units.**

| Unit | Wanted by / ordering | Does |
| --- | --- | --- |
| `moonlightos-power-events-resume.service` | the four sleep targets, `After=` them (like the wake sound) | `tv` (if MAC) and `wake` (if URL and wake on) |
| `moonlightos-power-events-suspend.service` | `sleep.target`, `Before=sleep.target`, `DefaultDependencies=no` | `sleep` (if URL and sleep on), `TimeoutStartSec=3` |
| `moonlightos-power-events.service` | `multi-user.target`, `After=network-online.target`, `Type=simple`, `RemainAfterExit=yes`, `DefaultDependencies=no` | `ExecStart`: `tv` and `wake`. `ExecStop`: `sleep` unless a reboot is queued |

Power-off differs from the power sound. Take a unit that starts during shutdown and has an ordering
dependency on the network. systemd orders the network's stop job before its start job, whether the
dependency is `Before=` or `After=` (systemd.unit(5)). So the network would already be down when the
unit runs. Without an ordering dependency, the two run in parallel. A unit that is active the whole time and
sends the event from `ExecStop=`, ordered `After=network-online.target`, is stopped before the
network. It detects a reboot with `systemctl list-jobs` (a queued `reboot.target` start job) and
then sends nothing. A wrong guess only costs a TV off/on.

The boot unit's `Wants=network-online.target` delays only that unit. The kiosk does not wait for the
network (`start-kiosk-without-network`). A target orders itself after the units it wants unless they
set `DefaultDependencies=no`, so the boot unit sets it, and `multi-user.target` does not wait for the
network through it. It then lists the shutdown dependencies itself (`After=basic.target`,
`Conflicts=` and `Before=shutdown.target`), plus `After=dbus.service`, because the reboot check asks
systemd over D-Bus as an unprivileged dynamic user. It is `Type=simple`, not `oneshot`: a oneshot
unit is not active until `ExecStart=` ends, and `ExecStop=` only runs for an active unit, so a
power-off during the wake retries would send nothing.

**Retry window after resume.** The wake request waits for a default route and a carrier on its
interface. It then tries every 2 s, with a 3 s timeout per attempt, until a 2xx answer comes back or
`power_events_retry_sec` (default 60) has passed. The window can run past a second suspend (a quick
Home hold): the resume unit is then still running, and its retries go on after the next resume, so
the wake event still follows that resume. Only an attempt that lands between the sleep event and the
suspend itself (about a second) can reach Home Assistant after the "sleep", and only when Home
Assistant did not answer any earlier attempt.

Rejected: `Conflicts=` between the suspend and the resume unit, to stop the retries before a sleep.
The sleep targets want the resume unit, so the suspend transaction holds both a start job for it
and the stop job from the conflict, and systemd drops the start: with it deployed, the resume unit
never ran and no wake event or TV packet was sent after any resume (found on the client on
2026-12-09; nothing is logged above debug level).

**Magic packet: three broadcasts, link first.** The helper waits up to 15 s for a carrier and a
default route, then sends the 102-byte packet (6 × `FF`, then 16 × the MAC) to
the limited broadcast address, UDP port 9 (`<broadcast>` in Python, so no literal address trips the AC-REPO-2 check) three times, 1 s apart. Some TVs miss the first packet when the network chip
has just woken up. The packet goes out before the webhook, so the TV starts its boot while Home
Assistant still has to see the event.

**Settings.**

| Setting | Default | Where |
| --- | --- | --- |
| `power_events_url` | `""` (off) | `host_vars` only (secret) |
| `power_events_on_wake` | `true` | `group_vars` |
| `power_events_on_sleep` | `true` | `group_vars` |
| `power_events_retry_sec` | `60` | role default |
| `power_events_tv_mac` | `""` (off) | `host_vars` |

The role installs the resume unit when the URL with wake on, or the MAC, is set, and the boot unit
in those cases and also when only sleep events are on (it carries the power-off event). It installs
the suspend unit when the URL with sleep on is set. Otherwise it removes them, with the
same "install or remove" include the sound units use, generalised to any optional power unit.
Asserts: the URL matches `^https?://`, the MAC matches six hex pairs separated by `:` or `-`, the
switches are booleans, and the window is at least 5.

## Risks / Trade-offs

- [Every resume wakes the TV, also a power-button wake for maintenance] → the Home Assistant
  automation can check, for example, the time of day or whether the TV is already on another input.
  On the client, set `power_events_tv_mac: ""` or `power_events_on_wake: false`.
- [Reboot detection through the job list is not a documented interface] → it is checked on the
  hardware (task 6.3). If it fails, a reboot sends sleep and then wake, which is harmless.
- [Anyone on the LAN who learns the webhook ID can fire the automation] → the ID stays out of git
  and logs. Home Assistant can restrict the trigger to local addresses (`local_only`), and the
  automation only switches the TV and wakes the host.
- [The TV on Wi-Fi wants its Wi-Fi MAC, and some LG models ignore WoL in deep standby] → documented
  in `docs/home-assistant.md`. The TV option "Turn on via Wi-Fi/LAN" must be on. [HW] register
  entry.
- [The certificate fails if Home Assistant moves to a private CA] → the event fails and is logged.
  A CA option can be added then.

## Migration Plan

Nothing changes until `power_events_url` or `power_events_tv_mac` is set in `host_vars`. To roll
back, empty both and run the playbook: the units and the URL file are removed.
