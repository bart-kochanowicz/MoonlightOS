# stream-settings Specification

## Purpose
Defines which Moonlight stream settings provisioning controls (resolution, frame rate, codec, decoder,
bitrate and the other kiosk-related options) and which ones it leaves to Moonlight, such as paired
hosts.

## Requirements

### Requirement: Managed stream profile
Provisioning SHALL set Moonlight's stream settings for the kiosk user to 3840x2160 at 60 FPS, HEVC,
forced hardware decoding, SDR, stereo audio, full-screen stream and UI, V-Sync on, and returning to
the app grid when a stream ends instead of quitting the app on the host. [LOCAL]

#### Scenario: Fresh client
- **WHEN** provisioning runs on a client where Moonlight has never been started
- **THEN** the kiosk user's `Moonlight.conf` has `width=3840`, `height=2160`, `fps=60`, `videocfg=2`, `videodec=1`, `hdr=false` and `quitAppAfter=false` in its `[General]` section

### Requirement: Provisional bitrate
The stream bitrate SHALL default to 90 Mb/s and SHALL be configurable. A higher value, up to 150 Mb/s,
is adopted only after the bitrate ladder in the implementation plan passes at that step; this is a
process rule, and provisioning does not enforce it. [LOCAL] for the default, [HW] for raising it
(AC-STREAM-*, HW-12)

#### Scenario: Default bitrate
- **WHEN** no bitrate is configured
- **THEN** `Moonlight.conf` has `bitrate=90000`

#### Scenario: Measured bitrate adopted
- **WHEN** the operator sets the bitrate to the highest ladder step that passed, for example 120000
- **THEN** the next run writes that value and restarts the kiosk once

### Requirement: Moonlight keeps its own state
Provisioning SHALL change only the keys it manages. Paired hosts, manually added hosts and every other
setting SHALL survive a playbook run, and Moonlight rewriting its file SHALL NOT make the next run
report a change. [HW] (AC-ANSIBLE-IDEMPOTENT)

#### Scenario: After pairing
- **WHEN** a host has been paired and the playbook runs again
- **THEN** the host is still paired, and the run reports no change for `Moonlight.conf`
