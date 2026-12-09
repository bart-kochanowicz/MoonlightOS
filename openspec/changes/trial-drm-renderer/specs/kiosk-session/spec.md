## MODIFIED Requirements

### Requirement: Kiosk display and renderer
Moonlight SHALL run without desktop integration. The kiosk role SHALL default to the EGL renderer
over VA-API, and a setting SHALL switch it to try the DRM plane renderer first. The site settings
SHALL record the renderer the client runs. Phase 1 measured EGL as faster (HW-04); the client runs
the DRM renderer as a long-term trial until HW-04 records a decision.
[LOCAL] for the setting, [HW] for the choice (AC-HW-RENDERER, AC-HW-DECODER, HW-04)

#### Scenario: Default renderer
- **WHEN** the DRM-renderer preference is off
- **THEN** the kiosk environment sets `GL_IS_SLOW=0` and `HAS_DESKTOP_ENVIRONMENT=0`

#### Scenario: DRM renderer preference
- **WHEN** the DRM-renderer preference is on
- **THEN** the kiosk environment sets `GL_IS_SLOW=1`

#### Scenario: Site choice
- **WHEN** the playbook runs with the site settings in `ansible/inventory/group_vars/moonlight_clients.yml`
- **THEN** the client's kiosk environment has the `GL_IS_SLOW` value of the site's renderer setting, whatever the role default
