# Proposal

## Why

`openspec/specs/` is empty, so the next change has nothing to write a delta against. The intended
behaviour of MoonlightOS is spread across `README.md`, `docs/implementation-plan.md` and the Ansible
roles. This change records what the phase 0 repository already delivers as baseline specs, before any
phase 1 or phase 2 work starts changing that behaviour.

## What Changes

- Add one baseline spec per capability that exists today, written from the roles, scripts and docs
  as they are on `main`. Nothing in `ansible/`, `scripts/` or `docs/` changes.
- Mark every requirement **[LOCAL]** (provable with `scripts/validate.sh`) or **[HW]** (needs the
  M720q, the TV, the controller or the Sunshine host), and name the matching AC-* or HW-* ID from
  `docs/implementation-plan.md`.
- [HW] requirements state the intended behaviour. Writing them down does not mean they pass: their
  status stays in the hardware verification register, and every HW-* item is still `open`.

Phase: **phase 0** (repository and desk checks) in `docs/implementation-plan.md`.

Out of scope:

- Any change to roles, defaults, helpers or scripts, including fixes found while writing the specs.
  Those are listed in design.md and become their own changes.
- Phase 3 (suspend, wake, TV control) and the separate extensions (ISO, HDR, MQTT and others). They
  are not built, so they get no spec.
- Picking the final values that phase 1 has to measure (bitrate, renderer, ALSA PCM, connector name).
  The specs record today's defaults and say they are provisional.

## Capabilities

### New Capabilities

- `client-provisioning`: what one playbook run guarantees: target checks, preconditions, role order,
  idempotency, and respect for maintenance mode.
- `client-hardware`: graphics, VA-API decode, input tools and HDMI audio routing on the M720q.
- `moonlight-package`: building Moonlight Qt from upstream's pinned recipe and installing it on the
  client only after its checksum is verified.
- `kiosk-session`: booting into Moonlight Qt on tty1 as an unprivileged user, the kms/cage session
  types, renderer selection, restarts, and the crash-loop fallback to a login prompt.
- `stream-settings`: the Moonlight stream settings Ansible owns (4K60, HEVC, hardware decode, bitrate)
  and the settings it leaves to Moonlight.
- `remote-maintenance`: SSH access, the persistent journal, maintenance mode, pairing over SSH, and
  the read-only diagnostics report.
- `repository-validation`: the local and CI checks that must pass before a change merges, and the
  rule against real addresses in the repository.

### Modified Capabilities

None. There are no existing specs.

## Impact

- New files only, under `openspec/changes/document-baseline-specs/`. After archive they move to
  `openspec/specs/<capability>/spec.md`.
- No code, configuration or dependency changes. `scripts/validate.sh` and CI also run
  `openspec validate --all --strict`, so the new specs have to pass it.
- [HW] checks: none are run by this change. The [HW] requirements it records map to the phase 1 and
  phase 2 acceptance criteria (AC-HW-*, AC-STREAM-*, AC-KIOSK-*) and to HW-01 to HW-12. Those stay
  open until the M720q test.
