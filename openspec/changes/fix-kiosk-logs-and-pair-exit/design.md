# Design

## Context

See proposal.md. The kiosk unit runs `/usr/local/libexec/moonlightos/kiosk-session` with
`PAMName=moonlightos-kiosk`. On the M720q, `/proc/<pid>/cgroup` of `moonlight-qt` is
`/user.slice/user-1001.slice/session-<n>.scope`, and its journal entries have
`SYSLOG_IDENTIFIER=kiosk-session` (the executable name) and `_SYSTEMD_UNIT=session-<n>.scope`.
`journalctl -u moonlight-kiosk` matched 23 lines for the boot, `journalctl -t kiosk-session` 2355.
`journalctl` cannot OR `-u` with a field match (`"+" can only be used between terms`).

`moonlight-qt pair <host> --pin <pin>` (Moonlight Qt 6.2.0, `CliPair.qml`) writes the host with its
`srvcert` to `~/.config/Moonlight Game Streaming Project/Moonlight.conf` when pairing succeeds, then
keeps its result dialog open. After a wrong PIN it logs `Incorrect PIN` and also keeps its dialog open.

## Decisions

**A fixed `SyslogIdentifier=` and `journalctl -t`.** The identifier is derived from
`kiosk_service_name` without `.service`, so it reads like the unit name. Alternatives:

- `journalctl _UID=<kiosk uid>`: also catches the kiosk user's systemd user manager and dbus, and the
  UID differs per install.
- `journalctl _SYSTEMD_UNIT=session-<n>.scope`: the session number changes on every restart.
- Keeping the process in the service cgroup (no `PAMName=`): loses the logind seat session.

**Detect success from the stored server certificate, not from the log.** Moonlight logs no line on
success, and the exact request sequence is an implementation detail. A host entry in the `[hosts]`
section must have both a matching `localaddress`, `manualaddress`, `remoteaddress` or `ipv6address`
and a non-empty `srvcert`. Ignore the port in `host:port` and `[v6]:port`. Compare DNS names
case-insensitively because Moonlight may lowercase them. Keep bare IPv6 addresses and the case of
interface names in IPv6 scope IDs intact. If the host was already
paired before the run, detection cannot tell a new pairing from the old one; the helper then waits for
Moonlight to exit or for the time limit, and says so.

**Detect a wrong PIN from the log.** Moonlight logs `Incorrect PIN` (Qt Critical) and then waits on
its dialog; the helper looks for that line under its own identifier since its start and gives up at
once. If the wording changes, the time limit still ends the run.

**A time limit with a default of 10 minutes** (`MOONLIGHTOS_PAIR_TIMEOUT`, seconds), long enough to
walk to the Sunshine host and type the PIN. Ctrl+C ends the pairing session too; the existing EXIT trap
starts the kiosk in every case.

## Risks / Trade-offs

- [Moonlight changes its settings format] → detection never succeeds, and the helper falls back to the
  time limit and reports "not paired" even if pairing worked; the next `moonlightos-diag` or the TV shows
  the host. The settings keys are pinned with Moonlight Qt 6.2.0.
- [The kiosk restarts once when the new unit is installed] → expected for a unit change, as in earlier
  unit changes.
