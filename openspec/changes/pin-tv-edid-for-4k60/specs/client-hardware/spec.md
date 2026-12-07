# Spec Delta

## ADDED Requirements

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
