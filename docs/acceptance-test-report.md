# Acceptance test report (template)

Copy this file to `test-results/<date>-<phase>.md` (ignored by Git) for each test session, or fill in
a redacted copy here once results are final. Criteria IDs refer to
[`implementation-plan.md`](implementation-plan.md).

## Session

| Field | Value |
| --- | --- |
| Date | |
| Phase | 1 (manual) / 2 (kiosk) |
| Tester | |
| Client BIOS version | |
| Kernel (`uname -r`) | |
| Moonlight package (`dpkg-query -W moonlight-qt`) | |
| iHD driver version (`vainfo`) | |
| Sunshine version (`serverinfo` appversion) | |
| Host GPU driver version | |
| Session type | kms / cage |
| Renderer setting | `GL_IS_SLOW=0` (EGL) / `GL_IS_SLOW=1` (DRM) |
| Renderer in log | `Renderer '...' with '...' backend chosen` |
| TV model, picture mode, Game mode on/off | |
| Network path | same VLAN / routed between VLANs; link speeds |
| Content used | (game + scene, or testufo) |

## Hardware checks

| ID | Result (pass/fail) | Evidence (command output, notes) |
| --- | --- | --- |
| AC-HW-DISPLAY | | connector: ; mode in menu: ; mode in stream: |
| AC-HW-VAAPI | | |
| AC-HW-DECODER | | log lines: ; intel_gpu_top Video %: |
| AC-HW-AUDIO | | PCM: |
| AC-HW-PAD | | receiver VID:PID: ; driver: |
| AC-HW-RENDERER | | |
| AC-HW-KMS-OR-CAGE | | |

## Streaming runs (10 minutes each)

Values from the `Global video stats` block at the end of each stream.

| Run | Bitrate (Mb/s) | Renderer | Rendering FPS | Avg decode (ms) | Net drops (%) | Jitter drops (%) | Frame queue delay (ms) | Rendering time incl. V-sync (ms) | Host processing latency avg (ms) | Smoothness notes | Pass? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 90 | EGL | | | | | | | | | |
| 2 | 90 | DRM | | | | | | | | | |
| 3 | 100 | | | | | | | | | | |
| 4 | 120 | | | | | | | | | | |
| 5 | 150 | | | | | | | | | | |

## Input lag (separate from decode time)

Method: 240 fps camera filming the controller and the TV; frames from button press to first on-screen
change; 1 frame = 4.17 ms.

| Run | Bitrate | Renderer | Samples | Median (ms) | p90 (ms) | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| | | | 20 | | | |

## Kiosk checks (phase 2)

| ID | Result | Evidence |
| --- | --- | --- |
| AC-KIOSK-BOOT | | power-on to menu: s |
| AC-KIOSK-USER | | |
| AC-KIOSK-CRASH | | back in s |
| AC-KIOSK-EXIT | | |
| AC-KIOSK-DISCONNECT | | |
| AC-KIOSK-NETLOSS | | |
| AC-KIOSK-PAD-REPLUG | | |
| AC-KIOSK-CRASHLOOP | | |
| AC-KIOSK-REPAIR | | |
| AC-KIOSK-STREAM | | |
| AC-ANSIBLE-IDEMPOTENT | | run 2 recap: ; run 3 (check) recap: |
| AC-BOOT-SILENT | | steps seen on the TV: ; power button to menu: s |
| AC-BOOT-MENU | | Esc: ; Shift: |
| AC-BOOT-RESCUE | | recovery entry: ; edited kernel line, admin login and `sudo -v`: |
| AC-BOOT-HANDOFF | | black screen between logo and menu yes/no |
| AC-BOOT-FALLBACK | | maintenance reboot prompt: ; crash-loop prompt: ; cursor yes/no |
| AC-BOOT-OFF | | poweroff / power button / reboot: logo, text, sound |
| AC-BOOT-REVERT | | `dpkg --verify grub-common plymouth`: |

## Power checks (phase 3)

| ID | Result | Evidence |
| --- | --- | --- |
| AC-POWER-PAD-WAKE | | pad on to menu: s |
| AC-POWER-PAD-SLEEP | | |
| AC-POWER-RESUME | | |
| AC-POWER-SOUND-WAKE | | pad wake: ms; power button: ms; boot: heard yes/no |
| AC-POWER-SOUND-SLEEP | | before suspend: s; before power-off: s; reboot silent yes/no |
| AC-POWER-GUIDE-SLEEP | | pad off to suspend: s; short press / timeout / stream: |

## Decisions taken

| Setting | Value | Reason |
| --- | --- | --- |
| `kiosk_session` | | |
| `kiosk_prefer_drm_renderer` | | |
| `kiosk_moonlight_bitrate_kbps` | | |
| `hardware_alsa_hdmi_pcm` | | |
| `kiosk_eglfs_output_name` / mode | | |

## Open issues
