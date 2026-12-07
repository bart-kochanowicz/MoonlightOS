# Proposal

## Why

A rehearsal run against a Debian 13 amd64 VM showed that when a playbook run fails, the handlers
notified before the failure never run, and the next run does not notify them again because the files
are already in place. In the rehearsal, the SSH hardening drop-in and the journald settings were
written but sshd and journald were never reloaded. On the M720q the first run is likely to fail
somewhere (for example a missing package checksum), which would leave the SSH hardening inactive until
a reboot, with no sign of it in later runs.

## What Changes

- `ansible/ansible.cfg` sets `force_handlers = true`, so handlers notified before a failure still run
  at the end of a failed run.

Phase: **phase 2** (Ansible) in `docs/implementation-plan.md`.

Out of scope:

- Changing which tasks notify which handlers.
- Handlers lost by runs made before this change; a reboot, or touching the affected files, recovers
  those.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `client-provisioning`: adds the requirement that a failed run still applies the handlers of the
  changes it made.

## Impact

- `ansible/ansible.cfg` only. Applies to every playbook run that uses that config.
- [HW] checks: on the first real run on the M720q, confirm that a run failing after the base role still
  reloads sshd.
