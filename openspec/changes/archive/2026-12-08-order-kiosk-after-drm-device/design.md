# Design

## Context

The kiosk unit is ordered after logind, user sessions, Plymouth, `sound.target` and the tty1 getty.
None of these depends on the i915 driver having registered its DRM device. On the M720q,
`udevadm info /dev/dri/card0` shows `TAGS=:master-of-seat:seat:uaccess:`, without `systemd`. Debian's
`99-systemd.rules` tags sound, block, net and a few other subsystems, but not `drm`. So
`dev-dri-by\x2dpath-pci\x2d0000:00:02.0\x2dcard.device` does not exist and nothing can be ordered
after it.

## Goals / Non-Goals

**Goals:**
- The kiosk's first start finds the card node with its seat ACLs already applied.
- The wait is declared in the unit and visible with `systemctl list-dependencies`, not hidden in a
  script.

**Non-Goals:**
- Detecting the TV or waiting for a mode. The menu comes up on whatever output is connected, as today.

## Decisions

### Tag DRM cards with `TAG+="systemd"` in a kiosk-owned udev rule

The rule is `/etc/udev/rules.d/70-moonlightos-drm.rules`:
`SUBSYSTEM=="drm", KERNEL=="card[0-9]*", ENV{DEVTYPE}=="drm_minor", TAG+="systemd"`.

- **Units:** systemd creates a device unit for the node and for each `DEVLINKS` entry, so the
  `by-path` name used by `kiosk_drm_device` gets a unit too.
- **Timing:** the unit becomes active only after udev has run all rules for the event. The `uaccess`
  ACLs from `73-seat-late.rules` are therefore in place before the kiosk starts.
- **Card nodes only:** `card[0-9]*` alone would also match the connectors (`card0-DP-1`,
  `DEVTYPE=drm_connector`), so the rule also requires `DEVTYPE=drm_minor`. Render nodes are not
  `card*`.

The rule belongs to the kiosk role, because the kiosk is what needs it. `udevadm control --reload`
and `udevadm trigger --settle --action=change --subsystem-match=drm` run when the file changes, so the
running system gets the unit without a reboot.

### `Wants=` and `After=`, not `Requires=` or `BindsTo=`

With `Wants=` and `After=`, the kiosk start job waits for the device job. If the device never appears,
the device job times out, and then the kiosk is started anyway. It fails as it does today.

### Bound each wait with a drop-in on the device unit

Every automatic restart pulls the device job in again. With systemd's default device timeout of 90 s,
five starts never fit in the 120 s `StartLimitIntervalSec`, so the unit would never reach its start
limit or `OnFailure=getty@tty1`. Found in review of the first version.

- **The drop-in:** `/etc/systemd/system/<device unit>.d/moonlightos-kiosk-wait.conf` sets
  `JobRunningTimeoutSec=` to `kiosk_drm_wait_sec` (15 s). The card normally appears about 4.5 s after
  power-on.
- **Checked on the client** (systemd 257): a unit ordered after a missing device with a 5 s
  `JobRunningTimeoutSec=` drop-in started after 5 s instead of 90 s.
- **The guard:** the role asserts `burst x (wait + RestartSec) < interval`, here 5 x 17 = 85 < 120, so
  a change to one of these settings cannot quietly break the fallback.
- **Other device jobs:** the drop-in applies only to this device unit, and only when the kiosk pulls
  it in.

- **Rejected: `Requires=`.** It would turn a missing device into a dependency failure. The kiosk unit
  would never start or enter `failed`, so `OnFailure=` would not run and tty1 would stay black with no
  login prompt.
- **Rejected: `BindsTo=`.** It would also stop the kiosk when the device unit goes away. i915 does not
  remove the card node when the TV is unplugged, so this gains nothing and adds a way to stop the
  kiosk.

### Derive the unit name in the template

The device unit name is `kiosk_drm_device` escaped the way `systemd-escape --path --suffix=device`
does it:
- drop the leading `/`;
- replace `-` with `\x2d`;
- replace `/` with `-`.

This is exact for letters, digits, `:`, `_` and `.` (not leading), which covers every `/dev/dri` path.
The role asserts that `kiosk_drm_device` matches `^/dev/[A-Za-z0-9/:._-]+$` and has no `//` or `/.`,
so the template never has to escape anything else.

- **Rejected: run `systemd-escape` on the client during the play.** It would make the unit content
  depend on a command result, breaking the offline render test, and `--check` would show a different
  unit.

### Rejected: wait in `kiosk-session` or an `ExecStartPre=` loop

The power role's wake sound already polls for `/proc/asound/PCH` with `timeout` and a loop. That fits a
one-shot that may run after a resume. For the kiosk, a loop would:
- run inside the PAM session and the tty setup on every start, including crash restarts;
- check only that the node exists, not that udev has applied its ACLs;
- need its own time-out next to `TimeoutStartSec`.

`ExecStartPre=udevadm wait` would cover the ACLs. It still runs per start, as the kiosk user, and keeps
the dependency out of `systemctl list-dependencies`.

### Rejected: `After=systemd-udev-settle.service`

That service is deprecated upstream, waits for all devices rather than this one, and can add seconds
to every boot.

## Risks / Trade-offs

- [Another tagged device on the same `card*` pattern, such as a second GPU or a USB display adapter,
  gets a device unit too] → Harmless: nothing orders after those units.
- [The escape in Jinja drifts from systemd's rules for an unusual path] → The assert limits the
  character set. On the client, `systemctl list-dependencies` shows a missing unit as inactive, which
  is one of the [HW] checks.
- [If i915 fails to load, each start now waits up to 15 s before failing, so the login prompt comes
  after about 85 s instead of about 10 s] → Acceptable: the client is broken then anyway.
- [systemd's start limit is a fixed window from the first counted start, not a sliding one. If the
  window runs out partway through the failing starts, counting begins again, so the prompt can take
  up to about two intervals] → Measured on 2026-12-08 with a missing GPU right after another test: 9
  restarts and 195 s instead of 5 restarts and about 90 s. The same is true without the GPU wait, and
  the prompt still comes.
- [Changing `kiosk_drm_device` leaves the old path's drop-in directory behind] → Harmless: nothing
  pulls that device unit in. Delete it by hand if wanted.
- [If i915 ever takes longer than 15 s at boot, the first start fails as before this change] → The
  restart finds the card. 15 s is three times the measured time.

## Migration Plan

The playbook installs the rule, reloads udev, triggers the drm subsystem and updates the unit. Its
handlers reload systemd and restart the kiosk once.

Rollback: revert the commit and run the playbook, which restores the unit. The reverted role does not
know the udev rule, so it stays behind. It is harmless (an unused device unit) and can be deleted
with `sudo rm /etc/udev/rules.d/70-moonlightos-drm.rules`. There is no setting to turn the ordering
off.
