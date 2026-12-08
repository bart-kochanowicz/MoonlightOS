# Proposal

## Why

On most boots the kiosk starts before the i915 driver has created the GPU's device node
(`/dev/dri/by-path/pci-0000:00:02.0-card`). Moonlight exits with `Could not open DRM device (No such
file or directory)`, and systemd starts it again after `RestartSec`. Seen on the M720q on 2026-12-07 and
2026-12-08 (`NRestarts=1` after every reboot). This adds seconds to the boot, uses one of the five
starts the crash-loop guard allows, and leaves a fatal line in every boot log. Today the kiosk has
nothing to wait on: udev does not tag DRM cards for systemd, so the card has no device unit.

## What Changes

- The kiosk role installs a udev rule that tags DRM card nodes for systemd. systemd then has a device
  unit for the card and for each of its `/dev/dri/by-path` links.
- The kiosk unit wants and is ordered after the device unit of `kiosk_drm_device`. The unit name is
  derived from the setting, so a different GPU path changes it too.
- A drop-in limits that wait to `kiosk_drm_wait_sec` (15 s) per start, so a missing GPU still reaches
  the start limit and the login prompt.
- The role refuses a `kiosk_drm_device` that is not an absolute path under `/dev/` made of characters
  the template can escape.
- The offline template test checks the escaped device unit name for the default path.
- A new acceptance criterion, AC-KIOSK-BOOT-DRM: three cold boots with the kiosk restart count at 0
  and no `Could not open DRM device` line in the kiosk log.

Phase: **phase 2** (autostart and supervision) in `docs/implementation-plan.md`.

Out of scope:

- Waiting for the TV: for a connected output, a valid EDID or a probed mode. The kiosk still starts
  when the GPU is ready, whether or not the TV is on.
- The network ordering (change `start-kiosk-without-network`) and the crash-loop fallback, which stay
  as they are.
- Other GPUs or PCI paths beyond what the `kiosk_drm_device` setting already allows.

[HW] checks the change needs:

- After the playbook runs, `systemctl list-dependencies moonlight-kiosk.service` lists the card's
  device unit, and it is active (plugged).
- Three cold boots with `NRestarts=0` and no `Could not open DRM device` in
  `journalctl -b -t moonlight-kiosk`. The menu still appears within 60 s (AC-KIOSK-BOOT).
- AC-KIOSK-CRASHLOOP still ends at a login prompt.
- A second playbook run reports `changed=0`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kiosk-session`: adds a requirement that the kiosk starts only once its display device exists.

## Impact

- `ansible/roles/kiosk`:
  - a new udev rule file and an install task that reloads udev;
  - a `Wants=` and an `After=` line in `moonlight-kiosk.service.j2`;
  - an assert on `kiosk_drm_device`.
- `ansible/tests/render-case.yml`: an assertion on the rendered unit.
- `docs/implementation-plan.md`: AC-KIOSK-BOOT-DRM in the phase 2 table.
- `docs/troubleshooting.md`: the boot-time `Could not open DRM device` item points to the device unit.
- No new packages. udev and systemd come from Debian 13 (systemd 257).
