# client-hardware Specification

## Purpose
Covers the hardware support the client needs for 4K HEVC streaming on the M720q: Intel GPU firmware
and drivers, VA-API hardware decode, HDMI audio routing through the DisplayPort adapter, and tools for
checking the controller.

## Requirements

### Requirement: HEVC hardware decode available
The client SHALL provide the Intel iHD VA-API driver and the i915 firmware, so that the iGPU offers
HEVC Main decode through VA-API. [HW] (AC-HW-VAAPI, HW-03)

#### Scenario: vainfo on the render node
- **WHEN** `vainfo` runs on the iGPU render node after provisioning
- **THEN** it reports the iHD driver and lists `VAProfileHEVCMain : VAEntrypointVLD`

### Requirement: Display output at 4K60
The client SHALL drive the TV through the DisplayPort to HDMI adapter at 3840x2160 and 60 Hz.
[HW] (AC-HW-DISPLAY, HW-01)

#### Scenario: Connector and mode
- **WHEN** the adapter is plugged in and the TV is on
- **THEN** the adapter's DisplayPort connector reports `connected` and offers 3840x2160 at 60 Hz in `modetest`

### Requirement: Default audio goes to the TV
The ALSA default device SHALL be the HDMI/DP PCM that carries audio to the TV, and provisioning SHALL
NOT install a sound server. The PCM is configurable, because it depends on the connector the adapter
uses. [LOCAL]
for the configuration, [HW] for sound on the TV (AC-HW-AUDIO, HW-05, HW-07)

#### Scenario: Configured PCM
- **WHEN** provisioning runs with an HDMI PCM configured, for example `hdmi:CARD=PCH,DEV=0`
- **THEN** `/etc/asound.conf` makes that PCM the default playback device

#### Scenario: Sound on the TV
- **WHEN** a stream plays with the correct PCM configured
- **THEN** stream audio is heard from the TV through the adapter

### Requirement: Controller inspection tools
The client SHALL include tools to inspect input devices (`evtest`, `jstest`), so the controller can
be checked before Moonlight sees it. Controller support itself comes from the in-kernel driver.
[LOCAL] for the tools, [HW] for the controller (AC-HW-PAD, HW-06)

#### Scenario: Receiver detected
- **WHEN** the Xbox USB receiver is plugged in and the controller is on
- **THEN** `evtest` lists the controller as an input device and shows its button events

### Requirement: Optional pinned TV EDID
When `hardware_edid_override_file` names an EDID file, the client SHALL use that file instead of the
EDID the display reports on `hardware_edid_override_connector`, from boot on and in the running
system after the playbook run. When the setting is empty, nothing SHALL be pinned. [LOCAL] for the
configuration, [HW] for the behaviour

#### Scenario: 4K60 through a weak DP-to-HDMI link
- **WHEN** the pinned EDID comes from `scripts/make-tv-edid.py` and the client reboots
- **THEN** the connector lists 3840x2160@60 only at the reduced pixel clock, and the menu and a 4K60 stream run at that mode with sound

#### Scenario: Pin removed
- **WHEN** `hardware_edid_override_file` is emptied and the playbook runs, and the client reboots
- **THEN** the kernel command line has no `drm.edid_firmware`, and the connector shows the display's own modes again
