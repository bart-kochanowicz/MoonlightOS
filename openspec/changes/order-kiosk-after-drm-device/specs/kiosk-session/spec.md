# Spec Delta

## ADDED Requirements

### Requirement: Start after the display device exists
The kiosk SHALL NOT start before the configured GPU device node exists and udev has finished setting it
up. It SHALL start without further delay once the node is there, whether or not a display is
connected. If the node never appears, the kiosk SHALL still be started and fail as before, so the
crash-loop fallback to a login prompt still applies. [LOCAL] for the unit, [HW] for the boot
(AC-KIOSK-BOOT-DRM)

#### Scenario: Cold boot with a slow GPU driver
- **WHEN** the client boots and the GPU device node appears after the units the kiosk is otherwise ordered after
- **THEN** the kiosk starts once, after the node appears
- **AND** the kiosk log has no `Could not open DRM device` line and the restart count is 0

#### Scenario: Rendered unit
- **WHEN** the kiosk unit is rendered with the default GPU path
- **THEN** it wants and is ordered after that path's systemd device unit

#### Scenario: GPU never appears
- **WHEN** the configured GPU device node does not appear at all (driver not loaded, wrong path)
- **THEN** each kiosk start waits a bounded time and then fails, and the unit reaches its start limit
- **AND** tty1 shows a login prompt, at the latest about two start-limit intervals after the first start

#### Scenario: Invalid GPU path
- **WHEN** the GPU path setting is not an absolute path under `/dev/`, or has characters other than letters, digits, `/`, `:`, `.`, `_` and `-`
- **THEN** provisioning stops with a message before changing the client
