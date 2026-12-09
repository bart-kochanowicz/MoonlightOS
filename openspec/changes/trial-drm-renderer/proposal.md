# Proposal

## Why

On 2026-12-08 the client froze hard during a stream: the picture stopped, and the pad, the network
and SSH stopped answering. It was running the EGL renderer, which phase 1 chose (HW-04: about 7 ms
lower rendering time, and 0.6 % instead of 3.7 % of frames dropped for jitter, at 4K60 HEVC
90 Mb/s). The cause is not known. Temporary freeze diagnostics on the client are collecting data. The
owner asked to run the DRM plane renderer for a long time to see how it behaves, freezes included.

## What Changes

- The site setting `kiosk_prefer_drm_renderer` in `ansible/inventory/group_vars/moonlight_clients.yml`
  becomes `true`, so the client runs with `GL_IS_SLOW=1` (DRM plane renderer first, EGL fallback).
- The role default stays `false` (EGL). A new client, or the client with the setting removed, still
  gets EGL.
- The renderer requirement says that the site setting records the renderer the client runs, and
  that phase 1 is no longer the final word.
- HW-04 in `docs/implementation-plan.md` records the trial.

## Impact

- Expect a higher rendering time and more frames dropped for jitter than with EGL (phase 1 numbers).
- To go back to EGL, set the value to `false` and run the playbook. That restarts the kiosk, which
  ends a running stream.
- The trial ends with a decision recorded in HW-04. Archive this change then.
