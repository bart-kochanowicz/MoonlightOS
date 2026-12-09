# Tasks

## 1. Setting [LOCAL]

- [x] 1.1 Set `kiosk_prefer_drm_renderer: true` in `ansible/inventory/group_vars/moonlight_clients.yml`, with a comment on the trial and on going back. Keep the role default `false`. Verify `scripts/validate.sh` passes (the render cases cover both values)
- [x] 1.2 Record the trial in HW-04 of `docs/implementation-plan.md`

## 2. Trial [HW]

- [x] 2.1 Deploy to the client and verify `GL_IS_SLOW=1` in `/etc/moonlightos/kiosk.env` and an active kiosk after the restart (2026-12-09)
- [ ] 2.2 Confirm in a stream's log that Moonlight chose the DRM renderer (`journalctl -b -t moonlight-qt`, look for the `Renderer ... chosen` line), not the EGL fallback
- [ ] 2.3 Use the client normally for at least two weeks. Record any freeze, with the end of `journalctl -b -1` and `-t moonlightos-debug-freeze`, and any stutter compared with EGL
- [ ] 2.4 Decide which renderer to keep, record it in HW-04 and in the comment of the setting, and archive this change. If the freezes stopped, plan an OpenSpec change that removes the temporary freeze diagnostics or turns them into a `base` role setting
