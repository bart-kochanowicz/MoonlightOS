# Proposal

## Why

Two gaps in how a new Moonlight package reaches the client:

- `apt` installs a `.deb` only when its version differs from the installed one. A rebuilt package with
  the same version but different content (new checksum) is copied to the client and then ignored, so
  the old binary keeps running while the inventory claims the new checksum.
- Installing a new version does not restart the kiosk, so Moonlight keeps running the old binary until
  the next crash or reboot.

## What Changes

- When the package file on the client changes but its version does not, the playbook reinstalls it.
- Whenever the playbook installs or reinstalls Moonlight, it restarts the kiosk once at the end of the
  run (respecting maintenance mode, like every other kiosk restart).
- An unchanged package causes neither a reinstall nor a restart, so idempotency is unchanged.

Phase: **phase 2** (Ansible) in `docs/implementation-plan.md`.

Out of scope:

- Changing how the package is built or versioned (`scripts/build-moonlight-deb.sh`).
- Unattended upgrades and holding `moonlight-qt` (a separate extension in the plan).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `moonlight-package`: adds the requirement that a changed package reaches the running kiosk.

## Impact

- `ansible/roles/moonlight/tasks/main.yml`, new `ansible/roles/moonlight/handlers/main.yml`.
- The moonlight role now notifies the kiosk role's `Restart kiosk` handler.
- [HW] checks: update with a new version, update with the same version and a new checksum, and a
  second run reporting `changed=0`.
