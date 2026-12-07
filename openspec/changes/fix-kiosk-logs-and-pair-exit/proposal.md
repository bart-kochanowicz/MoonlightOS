# Proposal

## Why

The first phase 2 run on the M720q (2026-12-07) found two problems in remote maintenance:

1. **Moonlight's log is not under the kiosk unit.** `PAMName=` opens a logind session, and pam_systemd
   moves the kiosk process into that session's scope. Its output therefore carries
   `_SYSTEMD_UNIT=session-<n>.scope`, so `journalctl -u moonlight-kiosk` shows only systemd's start and
   stop lines. Every documented log command, the remote-maintenance spec and the Moonlight section of
   `moonlightos-diag` show nothing from Moonlight itself (no renderer line, no "Global video stats").
2. **`moonlightos-pair` does not return after a successful pairing.** `moonlight-qt pair` stores the
   host and then waits for its result dialog to be closed on the TV, so the helper blocks and the kiosk
   stays stopped until someone stops the pairing unit by hand. After a wrong PIN it waits the same way.

## What Changes

- The kiosk unit sets `SyslogIdentifier=moonlight-kiosk`, and every documented command, the diagnostics
  report and the unit comment read Moonlight's log with `journalctl -t moonlight-kiosk`. Service start
  and stop lines stay under `journalctl -u moonlight-kiosk`.
- `moonlightos-pair` runs pairing with its own identifier (`moonlightos-pair`), watches the kiosk user's
  Moonlight configuration for the host's server certificate, ends the pairing session as soon as it
  appears, and starts the kiosk again. It gives up when Moonlight logs a wrong PIN, after a time
  limit (default 10 minutes), or at Ctrl+C, and exits non-zero if the host is not paired.
- `moonlightos-diag` reports the restart count from systemd (`NRestarts`). The old count grepped for a
  string that systemd never prints.

Phase: **phase 2** (autostart, supervision and Ansible) in `docs/implementation-plan.md`.

Out of scope:

- Changing how the kiosk session is opened (`PAMName=`, logind seat session); it is what gives the
  kiosk user the GPU, input and sound devices.
- Unpairing, or pairing more than one host per run.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `remote-maintenance`: the journal requirement names the command that shows Moonlight's log, and the
  pairing requirement says the helper returns on its own after pairing or after a time limit.

## Impact

- `ansible/roles/kiosk/templates/moonlight-kiosk.service.j2`, `moonlightos.conf.j2`,
  `ansible/roles/kiosk/files/moonlightos-pair`, `moonlightos-diag`, `ansible/tests/render-case.yml`.
- `README.md`, `docs/troubleshooting.md`, `docs/implementation-plan.md`.
- The kiosk restarts once when the playbook installs the changed unit.
- [HW] checks: `journalctl -b -t moonlight-kiosk` shows the renderer line and a "Global video stats"
  block after a stream; `moonlightos-pair` returns by itself after a successful pairing and the kiosk
  menu comes back; with a wrong PIN it returns within seconds with a non-zero exit code.
