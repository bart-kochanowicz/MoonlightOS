# MoonlightOS implementation plan

Dedicated Moonlight client for the living-room TV: Debian 13 on a Lenovo ThinkCentre M720q Tiny,
Moonlight Qt full screen from boot, operated with an Xbox-compatible controller, streaming from Sunshine.

This plan covers **MoonlightOS**, the gaming subsystem of the Skylab platform: phases 0 to 3 and their
results. The platform's phases (S1 to S9; always-on operation, AI agents and what follows are planned)
are in [`roadmap.md`](roadmap.md), and how the parts fit together is in
[`architecture.md`](architecture.md).

Markers used below:

- **[HW]** needs the physical M720q (and usually the TV, controller and Sunshine host). Results are
  only accepted after this test; nothing marked [HW] counts as done from desk work alone.
- **[LOCAL]** can be checked on the workstation (`scripts/validate.sh`).

## Fixed context

| Item | Value |
| --- | --- |
| Client | Lenovo M720q Tiny, Core i3-8100T, Intel UHD 630 (Gen 9.5), 8 GB RAM, 256 GB SSD |
| Display | LG TV via an active DisplayPort 1.2 → HDMI 2.0 adapter (UGREEN DP139, HW-18); a DP-to-HDMI cable with the converter in its plug failed at 594 MHz (HW-15) |
| Host | Ryzen 7 7800X3D, RX 7900 XTX, Sunshine on Windows and on Bazzite (dual boot, [`dual-boot-host.md`](dual-boot-host.md)) |
| Network | Wired on both ends, UniFi, client and host possibly on different VLANs |
| Controller | GameSir Nova Lite, 2.4 GHz USB receiver in XInput mode (`3537:1040` while the pad is on, `3537:2106` while it is off), in-kernel driver |
| Known issue to avoid | Bazzite Steam Gaming Mode (Gamescope) stutters in menus on this hardware, hence no Steam/Gamescope/desktop in the default session |

## Architecture (MVP)

```
power on → firmware logo → GRUB (menu hidden, Esc within 2 s shows it) → kernel "quiet splash"
         → Plymouth: MoonlightOS logo (theme and i915 in the initramfs), kept until Moonlight draws
         → systemd (multi-user.target)
         → moonlight-kiosk.service   User=moonlight, PAMName=moonlightos-kiosk, TTYPath=/dev/tty1
             → logind session on seat0 (device ACLs, XDG_RUNTIME_DIR, DRM master)
             → /usr/local/libexec/moonlightos/kiosk-session
                 kms  (default): moonlight-qt → Qt EGLFS (UI) + SDL KMSDRM (stream)
                 cage (fallback): cage -s -- moonlight-qt → Qt Wayland + SDL Wayland
             → VA-API (iHD) HEVC decode → EGL renderer (default) or DRM plane renderer (GL_IS_SLOW=1)
             → audio: SDL ALSA → /etc/asound.conf default → hdmi:CARD=PCH,DEV=n
         Restart=always; after 5 failed starts in 120 s → unit failed → getty on tty1
sshd always runs independently of the kiosk.
```

In console mode (a start app is set, as on this client) one more unit sits in front of the kiosk:

```
         → moonlightos-console.service (kiosk-console, root): Plymouth logo + loader as the loading
             screen, Wake-on-LAN until the host answers, then starts moonlight-kiosk.service with
             `moonlight-qt stream <host> <app>` (Restart=no); opens the menu on Start+Select+LB+RB
             or when the app cannot be kept running; suspend and resume go back to the loading screen
```

- Moonlight Qt **6.2.0**, built with upstream's Debian packaging recipe; see
  [`moonlight-qt-on-debian.md`](moonlight-qt-on-debian.md) for the source, the version and what
  `embedded`/`gpuslow` mean. The kiosk sets their run-time equivalents (`HAS_DESKTOP_ENVIRONMENT=0`,
  `GL_IS_SLOW`).
- The kiosk account `moonlight` has no root rights and a locked password. Access to the GPU, input and
  audio comes from the logind session (ACLs) and from the groups `video`, `render`, `input`, `audio`.
- Repair over SSH: `sudo moonlightos-maintenance on|off|status`, `sudo moonlightos-diag`,
  `journalctl -b -t moonlight-kiosk`. Pairing without a keyboard: `sudo moonlightos-pair <address>`.

## Phase 0: repository and desk checks  [LOCAL]

Deliverables: README, this plan, the upstream note, the first-test procedure, the troubleshooting
checklist, the report template, the Ansible base (now 6 roles: base, hardware, boot, moonlight,
kiosk, power), build and validation scripts.

| ID | Criterion | How to check |
| --- | --- | --- |
| AC-REPO-1 | `scripts/validate.sh` passes: bash -n and shellcheck on every shell script, py_compile on the Python scripts, yamllint, agent setup (`AGENTS.md`, skill links), address check (AC-REPO-2), `openspec validate --all --strict`, inventory parse, `ansible-playbook --syntax-check`, template rendering and checks (kms/kms+DRM/cage, power, boot), ansible-lint (production profile) | Run it; CI runs it on every PR and `main` must not merge without it |
| AC-REPO-2 | No real addresses, users' secrets or keys in the repository | `scripts/validate.sh` (address check) fails on any IPv4 address outside the RFC 5737 documentation ranges (192.0.2.0/24, 198.51.100.0/24), loopback and 0.0.0.0, in tracked and new files; users, keys and secrets are checked by review |
| AC-REPO-3 | Upstream facts used in the docs are tied to a tag/commit | `moonlight-qt-on-debian.md` |
| AC-REPO-4 | A change of names or documents leaves `ansible/`, `packaging/` and `scripts/` unchanged; the next playbook run reports `changed=0` | `git diff --stat origin/main -- ansible packaging scripts` prints nothing [LOCAL]; one playbook run after the merge [HW] |

## Phase 1: manual vertical test on the M720q  [HW]

Procedure: [`first-test-m720q.md`](first-test-m720q.md). Results: [`acceptance-test-report.md`](acceptance-test-report.md).

| ID | Criterion |
| --- | --- |
| AC-HW-DISPLAY | The DisplayPort connector of the adapter reports `connected`, offers 3840x2160 at 60 Hz, and both the Moonlight UI and the stream run at 3840x2160@60 (checked with `modetest`/`i915_display_info`, not by eye). |
| AC-HW-VAAPI | `vainfo` on the render node shows the iHD driver with `VAProfileHEVCMain : VAEntrypointVLD`. |
| AC-HW-DECODER | During the stream the log shows `Using VAAPI accelerated renderer on KMSDRM` and `Renderer '<EGL or DRM>' with 'VAAPI' backend chosen`; the overlay shows HEVC at 3840x2160; `intel_gpu_top` shows load on the Video engine. A software-decoding run does not count. |
| AC-HW-AUDIO | Stream audio plays on the TV through the adapter; the PCM is recorded. |
| AC-HW-PAD | The controller is detected (`evtest`), navigates the Moonlight UI, works in the stream, ends the stream with Start+Select+LB+RB, and keeps navigating the UI after disconnecting, twice in a row. |
| AC-HW-RENDERER | EGL and DRM renderers compared on the same content and bitrate; choice recorded with numbers. |
| AC-HW-KMS-OR-CAGE | Either the direct DRM/KMS session passes all of the above, or the cage session was tested on the same stream and is better; the decision and reason are recorded. |

### Streaming acceptance (part of phase 1, repeated in phase 2 under the kiosk)

All runs: 3840×2160, 60 FPS, SDR, HEVC, hardware decoding forced, wired on both ends, the same
content with constant motion, **10 minutes** per run, values from the `Global video stats` block
logged when the stream ends.

| ID | Measure | Target (proposed, confirm after the first run) |
| --- | --- | --- |
| AC-STREAM-FPS | "Rendering frame rate" | ≥ 59.5 FPS average |
| AC-STREAM-DECODE | "Average decoding time" (decoder only) | ≤ 8 ms average, never consistently above the 16.7 ms frame budget |
| AC-STREAM-NETDROP | "Frames dropped by your network connection" | ≤ 0.1 % |
| AC-STREAM-JITTER | "Frames dropped due to network jitter" | ≤ 0.5 % |
| AC-STREAM-QUEUE | "Average frame queue delay" and "Average rendering time (including monitor V-sync latency)" | Recorded; no target, used to compare renderers |
| AC-STREAM-SMOOTH | Observed smoothness: no periodic stutter or tearing in a pan/UFO test, no audio dropouts | Pass/fail with notes; record a short phone video if anything is seen |
| AC-STREAM-LAG | End-to-end input lag, 240 fps camera, 20 samples | Reported as median and p90 in ms. **Reported separately from decode time**; no pass threshold in the MVP, but it must be measured before the MVP is closed. |

Bitrate ladder: start at **90 Mb/s** (inside 80-100). Then 100 → 120 → 150 Mb/s, one 10-minute run
each. Move up only if the previous step passed AC-STREAM-FPS/NETDROP/JITTER/SMOOTH. The kiosk default
(`kiosk_moonlight_bitrate_kbps`) is the highest step that passed, with one step of margin if the top
step was borderline. 150 Mb/s is Moonlight's slider maximum without "unlock bitrate".

Decode time is reported on its own because it measures only the client's decoder. Total input lag also
includes the controller, the host's capture and encode, the network, frame queueing, the display's
processing and the panel. A good decode time does not prove low input lag, and the other way round.

## Phase 2: autostart, supervision and Ansible  [LOCAL] + [HW]

Steps:

1. Copy `ansible/inventory/hosts.example.yml` to `hosts.yml`, fill in the address and admin user.
2. Put the phase 1 results into `group_vars/moonlight_clients.yml` or `host_vars/<host>.yml`
   (`hardware_alsa_hdmi_pcm`, `kiosk_prefer_drm_renderer`, optionally `kiosk_eglfs_output_name`,
   `kiosk_session`), plus `moonlight_deb_sha256`.
3. `ansible-galaxy collection install -r requirements.yml`
4. `ansible-playbook site.yml --ask-become-pass`
5. Pair for the kiosk user, either with the controller in the UI (host discovered) or with
   `sudo moonlightos-pair <sunshine-address>` over SSH (host on another VLAN, no keyboard).

| ID | Criterion |
| --- | --- |
| AC-KIOSK-BOOT | Cold boot to the Moonlight menu on the TV without any input, in ≤ 60 s from power-on (record the time). |
| AC-KIOSK-BOOT-OFFLINE | Cold boot with the client's network cable unplugged → Moonlight menu on the TV in ≤ 60 s (record the time); after plugging the cable in, paired hosts become reachable without restarting Moonlight. |
| AC-KIOSK-BOOT-DRM | Three cold boots: `systemctl show -p NRestarts moonlight-kiosk` is 0 and `journalctl -b -t moonlight-kiosk` has no `Could not open DRM device` (the kiosk waits for the GPU instead of restarting). |
| AC-KIOSK-USER | `ps -o user= -C moonlight-qt` shows `moonlight`; the account is not in `sudo`; `loginctl` shows its session on seat0, tty1, active. |
| AC-KIOSK-CRASH | `sudo pkill -KILL moonlight-qt` → menu back on the TV in ≤ 10 s, controller works. |
| AC-KIOSK-EXIT | Choosing quit in the Moonlight UI → menu back (Restart=always). |
| AC-KIOSK-DISCONNECT | Start+Select+LB+RB during a stream → app grid; controller works; repeated 3 times. |
| AC-KIOSK-NETLOSS | Unplug the client's network cable during a stream for 5 s → Moonlight shows an error and returns to the menu; after re-plugging, a new stream starts from the pad. A pull longer than `power_host_sleep_wait_sec` (10 s in the inventory) suspends the client instead (AC-POWER-HOST-SLEEP). |
| AC-KIOSK-PAD-REPLUG | Unplug and re-plug the USB receiver in the menu and during a stream → the controller works again without restarting Moonlight. |
| AC-KIOSK-CRASHLOOP | With a broken setting (e.g. `kiosk_extra_env: {QT_QPA_PLATFORM: none}`) the unit fails after 5 starts, tty1 shows a login prompt, SSH works, and `sudo moonlightos-maintenance on/off` brings the kiosk back after reverting. |
| AC-KIOSK-REPAIR | With the kiosk running, `sudo moonlightos-maintenance on` → login prompt on tty1, kiosk stays off after reboot; `off` → kiosk back. |
| AC-KIOSK-STREAM | The phase 1 streaming acceptance (AC-STREAM-*) passes again under the kiosk service at the chosen bitrate. |
| AC-ANSIBLE-IDEMPOTENT | See below. |

### Boot screen

Role `boot`, archived OpenSpec changes `silent-boot-with-logo`, `fewer-boot-screen-changes` and
`boot-handoff-and-maintenance-prompt` (spec: `openspec/specs/boot-screen`). After changing a boot
setting, do the first reboot with a USB keyboard on the client and someone at the TV.

Expected sequence on the TV: Lenovo logo → black (sync) → at most a flash of GRUB's own text →
black (sync to 4K) → MoonlightOS logo → Moonlight menu. First boots on 2026-12-08, before
`fewer-boot-screen-changes`, showed eleven steps: a second Lenovo logo (GRUB's graphics mode),
"Loading Linux" and a black gap before the menu; 28 s from the power button to the menu (40 s
before the `boot` role). After `fewer-boot-screen-changes`: 23 s, with a blinking cursor and a
black gap before the menu left. After `boot-handoff-and-maintenance-prompt` and the VGA cursor fix
(#22): Lenovo logo → black → black → MoonlightOS logo → Moonlight menu, 21 s.

| ID | Criterion |
| --- | --- |
| AC-BOOT-SILENT | Three cold boots without input: no GRUB menu, the MoonlightOS logo at the TV's mode, no kernel or systemd text, then the Moonlight menu within 60 s (AC-KIOSK-BOOT); record the times and any GRUB text seen. |
| AC-BOOT-MENU | Esc on a USB keyboard during the 2 s wait shows the GRUB menu with the recovery entries; holding Shift is tried and recorded. |
| AC-BOOT-RESCUE | The recovery entry boots with boot text; the edited default entry (`splash`, every `quiet` and `loglevel=3` removed, `systemd.mask=moonlight-kiosk.service` added) gives a login prompt on tty1 where the admin user can use `sudo`. |
| AC-BOOT-HANDOFF | The screen goes from the logo straight to the Moonlight menu, with no text, cursor or black gap (with `boot_splash_retain: true`; Plymouth is deactivated before the kiosk and quits after Moonlight's picture is on screen). |
| AC-BOOT-FALLBACK | With maintenance mode on, and after AC-KIOSK-CRASHLOOP, the TV shows a usable login prompt on tty1, not a frozen logo. |
| AC-BOOT-OFF | `systemctl poweroff`, the power button and `systemctl reboot` show the logo and no shutdown text; the power sound still plays before power-off and not on reboot. |
| AC-BOOT-REVERT | `boot_grub_menu_hidden: false` and `boot_splash_enabled: false`, playbook, reboot: the GRUB menu is back, `/proc/cmdline` has no `splash`, `dpkg --verify plymouth` is clean. |

### Idempotency check

The playbook must not report changes when nothing changed:

```sh
cd ansible
ansible-playbook site.yml --ask-become-pass                            # run 1: changes expected
ansible-playbook site.yml --ask-become-pass | tee /tmp/run2.log        # run 2
grep -E "^\S+\s+:\s+ok=" /tmp/run2.log                                  # must show changed=0 failed=0
ansible-playbook site.yml --ask-become-pass --check --diff             # run 3: changed=0, empty diff
```

Pass: run 2 and run 3 report `changed=0` and `failed=0` for the client, and the kiosk was not
restarted by run 2 (`systemctl show -p NRestarts,ActiveEnterTimestamp moonlight-kiosk` unchanged).

Known causes of false changes, already handled:

- Moonlight rewrites `Moonlight.conf` and writes booleans as lowercase `true`/`false`; Ansible
  writes the same strings.
- `apt` cache refreshes are combined with package installs, so a refresh alone does not count.
- Read-only `command` tasks have `changed_when: false`.

One deliberate exception: if the kiosk is in maintenance mode, Ansible does not start it and prints a
note instead.

`--check` on a fresh machine fails at the `.deb` install (the file is not copied in check mode); use
check mode only after the first real run.

## Phase 3 (after the MVP): power and TV control  [HW]

Order: measure first, automate second. Each item ends with a short note on what worked on this
hardware.

1. **Suspend and resume of the M720q.**
   - `systemctl suspend` from SSH; check S3 (`cat /sys/power/mem_sleep` should offer `deep`), resume
     time, that the display comes back at 4K60, audio works, and Moonlight still has its hosts.
   - Kiosk behaviour after resume: if Moonlight or SDL loses the DRM output or the controller, add a
     `systemd-sleep` hook that restarts `moonlight-kiosk.service` after resume.
   - Idle policy: suspend after N minutes in the menu (no stream). Moonlight has no idle hook, so this
     needs a small watcher (for example a systemd timer checking for active stream sockets/UDP traffic
     to Sunshine). Never suspend during a stream on a timer; only the Home hold ends a stream and
     suspends (OpenSpec change `sleep-from-a-stream`).
   - **Measured 2026-12-07 (monitor, not the TV):** `mem_sleep` is `s2idle [deep]`; S3 entry and resume
     work; resume takes about 1 s, the kiosk keeps running (no restart), the display comes back at
     4K60, audio and the controller work, and the Sunshine host is online again about 9 s later. A
     stream right after resume was normal. Implemented as "suspend after the controller has been off
     for 15 minutes" (role `power`, OpenSpec change `sleep-and-wake-with-controller`, archived).
   - **On the TV with the role, 2026-12-08:** pad off → suspend after the full 900 s (counting paused
     while an SSH session was open), with the sound; the pad wakes the client, the menu and the pad
     work without a kiosk restart, the wake sound starts about 10 ms after resume. Not timed with a
     stopwatch yet (AC-POWER-PAD-WAKE), and no stream after resume tried yet (AC-POWER-RESUME).
   - **Power sound, prototype measured 2026-12-07:** the internal speaker is `ALC233 Analog`, card `PCH`
     device 0 (HDMI/DP are devices 3, 7, 8); mixer `Master` (0-87, 0 dB at 87, out of the box 69 % =
     -20 dB, audible but quiet) and `Speaker`. A oneshot unit wanted by the sleep targets and ordered
     after them started 16 ms after an RTC wake and 8 ms after a power-button wake from S3, and the
     beep was heard; the kiosk was not affected. A 4 kHz, 0.20 s beep was picked by ear over a jingle,
     a chord swell and lower beeps. Implemented as one sound at boot, after resume, before suspend and
     before power-off (OpenSpec change `power-sounds-and-guide-sleep`, HW-16).
   - **Power sound with the role, 2026-12-07 (no display connected):** the sound unit started 10-15 ms
     after a pad, power-button or RTC wake; before a suspend it played for about 1.0 s, and before
     power-off it finished before `shutdown.target`; a reboot was silent. At boot the HDA codec
     registered about 0.9 s after `sound.target`, so the "on" unit waits for `/proc/asound/PCH`.
     With `power_sound_device` pointing at a missing device, suspend and resume still worked and the
     units logged `audio open error`.
2. **Wake the M720q with the controller.** Depends on the receiver, BIOS and driver:
   - BIOS option for USB wake from S3 must exist and be enabled; Lenovo's Tiny BIOS options vary by
     version.
   - `/proc/acpi/wakeup` must have `XHC` enabled, and the receiver's
     `/sys/bus/usb/devices/<port>/power/wakeup` set to `enabled` (udev rule).
   - The receiver must signal remote wake when the controller is switched on. The Xbox 360 receiver
     with `xpad` and the Xbox Wireless Adapter with `xone` behave differently; test, do not assume.
   - **Measured 2026-12-07:** the GameSir receiver declares no remote wakeup (`bmAttributes 0x80`) and
     has no `power/wakeup` attribute, but it re-enumerates when the pad is switched on (`3537:2106` →
     `3537:1040`). With `power/wakeup` enabled on the root hub (`usb1`), that wakes the client from S3.
     Switching the pad off wakes it too, which is why the client only suspends after the pad is off
     (HW-14). BIOS M1UKT79A needed no change.
   - **Sleep with the Home button, measured 2026-12-07:** the GameSir Nova Lite reports Home as
     `BTN_MODE` (316); a short press lasted 0.22 s. Held, the pad switched itself off after about 4.9 s
     and the receiver went back to `3537:2106`. A hold of `power_guide_hold_sec` (3 s) therefore makes
     the next "controller gone" suspend right away, through `pad-sleep` and its guards (HW-17).
     With the role: Home held 3 s → request; the pad went off 2 s later; `pad-sleep` took the request
     and the client was asleep about 1.4 s after the pad went off, with the sound. A short press left
     no request; with `power_guide_sleep_enabled: false` a hold only switched the pad off and the
     normal grace period applied. Not yet checked: a pad that times out by itself, a hold during a
     stream.
   - **Alternative: Wake-on-LAN of the M720q.** BIOS "Wake on LAN" enabled, `ethtool -s <if> wol g`
     persisted with a systemd `.link` file (`WakeOnLan=magic`), and the magic packet sent by Home
     Assistant (same VLAN, or a directed broadcast/relay on UniFi).
3. **Wake-on-LAN of the Sunshine host.**
   - Enable WoL in the host's BIOS and OS (Windows: NIC "Wake on Magic Packet", disable fast startup if
     it prevents WoL; Linux: `ethtool`).
   - Moonlight can send WoL for a known offline host ("Wake PC"), but a broadcast does not cross
     VLANs. Preferred: Home Assistant sends the magic packet on the host's VLAN.
   - Flow: controller wakes the M720q → kiosk starts → Moonlight shows the host as offline → "Wake PC"
     or HA automation → host online.
   - **Implemented on the client (OpenSpec change `notify-home-assistant-on-power`):** the client
     sends a `wake` event to a Home Assistant webhook after every resume and at boot, and HA wakes the
     host by unicast. A unicast packet reaches a host that has slept long only with ARP offload on its
     adapter. Contract and an example automation: `docs/home-assistant.md` (AC-POWER-NOTIFY,
     AC-POWER-CHAIN).
4. **LG TV power and HDMI input via Home Assistant.**
   - HA `webostv` integration; TV option "Turn on via Wi-Fi/LAN" (or "Mobile TV On") enabled.
   - On M720q resume: the client calls an HA webhook (or HA notices the client is up via ping/MQTT later),
     HA powers the TV on with WoL and runs `media_player.select_source` for the right HDMI input.
   - HDMI-CEC is not an option on this chain: the Intel iGPU has no CEC on DisplayPort, and the active
     adapter does not add it.
   - On TV off/idle: optionally suspend the client.
   - **Implemented on the client (same change):** a broadcast from HA does not reach the TV on the
     client's network, so the client sends the TV's magic packet itself (`power_events_tv_mac`), before
     the `wake` event. HA then switches the input, and on `sleep` it may switch the TV off
     (AC-POWER-TV-WAKE, HW-23, HW-24).

Acceptance for the parts implemented so far (role `power`):

| ID | Criterion |
| --- | --- |
| AC-POWER-PAD-WAKE | Client suspended, controller switched on → Moonlight menu on the TV and the controller moves the focus, without a kiosk restart, in ≤ 20 s (record the time). |
| AC-POWER-PAD-SLEEP | Controller switched off in the menu → the client suspends after `power_pad_sleep_grace_sec` (15 minutes); it does not suspend if the controller is back within that time, during a stream, in maintenance mode, or with an SSH session open; `journalctl -t moonlightos-pad-sleep` says why. |
| AC-POWER-RESUME | After resume, a stream started from the controller plays at the configured mode with sound and controller input. |
| AC-POWER-SOUND-WAKE | The power sound plays from the internal speaker within 1 s of every wake (controller, power button) and once during boot (`power_sound_on_boot`). |
| AC-POWER-SOUND-SLEEP | The same sound plays before every suspend (pad sleep, Home hold, `systemctl suspend`) and before power-off, delaying them by no more than 2 s; a reboot is silent; a broken sound device never blocks a power transition. |
| AC-POWER-GUIDE-SLEEP | Home held in the menu until the pad switches itself off → the client suspends within 5 s of the pad going off and `journalctl -t moonlightos-pad-sleep` names the Home request. During a stream the same hold ends the stream (the kiosk restarts to the menu) and the client suspends within 10 s of the pad going off; after the next resume the start app streams without an error dialog. A short press, a pad that times out on its own (also during a stream), maintenance mode and an open SSH session do not suspend right away. |
| AC-POWER-NOTIFY | With `power_events_url` set: one `wake` event reaches the receiver within 15 s of every wake (controller, power button) and once after a cold boot; one `sleep` event before every suspend (pad sleep, Home hold, `systemctl suspend`) and before power-off, none on reboot; a receiver that is down or a missing cable delays a suspend by no more than 3 s and leaves resume and the kiosk alone; the journal (`-t moonlightos-power-events`) shows failures without the URL path. |
| AC-POWER-TV-WAKE | With `power_events_tv_mac` set and the TV in standby with network wake on: the TV switches on within 10 s of a pad wake (record the time). |
| AC-POWER-CHAIN | Client, TV (standby, other input) and Sunshine host (asleep at least 30 minutes) all off; controller switched on → Moonlight menu on the TV with the host online, with no other input (record the time). |
| AC-POWER-HOST-SLEEP | "Sleep" in Steam Big Picture on the host during a stream → about `power_host_sleep_wait_sec` (10 in the inventory) s after Moonlight reports the lost connection the client shows the menu, plays the power sound, sends the sleep event (the TV goes off) and suspends; `journalctl -t moonlightos-host-sleep` says the host stopped answering. Quitting the stream from the controller, the app quitting on the host, a host that answers again within the wait, maintenance mode and an SSH session keep the client awake. |
| AC-POWER-ALWAYS-ON | With `power_always_on: true`, the controller off for more than `power_pad_sleep_grace_sec` with no SSH session, or the TV switched off → the client stays awake and accepts SSH; `systemctl is-enabled suspend.target` prints `masked`, also after a reboot. |

The Home Assistant side of items 3 and 4 lives outside this repository; `docs/home-assistant.md`
has the contract and an example.

### Start app: straight into the game library

After boot and after every resume, once the host answers on TCP 47989, the client streams one app
(`kiosk_start_app`, Steam Big Picture). Meanwhile it sends Wake-on-LAN packets to the host's address
if `kiosk_start_host_mac` is set. Moonlight's own `stream` command waits only 30 s for a host and
then shows an error dialog, so the client waits for the host itself first.

The first version (OpenSpec change `start-app-on-wake`) waited in the Moonlight menu and went back to
it when the stream ended (AC-KIOSK-START-APP, AC-KIOSK-START-APP-WAKE). Since 2026-12-09 console
mode (`console-loading-screen` and `quiet-stream-launch`) replaces that: the boot logo with a loader
is the loading screen, a patched Moonlight shows only the logo on black while it connects, and the
menu opens only on request or when the app cannot be kept running (AC-KIOSK-CONSOLE-*). The two
older criteria are kept as a record and no longer apply.

| ID | Criterion |
| --- | --- |
| AC-KIOSK-START-APP | With `kiosk_start_host` set and the host awake and paired: cold boot → logo, menu, then Big Picture streams with sound and controller within 60 s of power-on; quitting the stream (Start+Select+LB+RB, or Big Picture closed on the host) shows the menu, and the app does not start again until the next boot or resume. |
| AC-KIOSK-START-APP-WAKE | Client and host asleep for at least 30 minutes, `kiosk_start_host_mac` set; pad switched on → menu, the host wakes from the client's packets, and Big Picture streams once it answers (record pad on → menu → host answering → stream). A stream started by hand during the wait is not cut off; host off for longer than `kiosk_start_host_wait_sec` → the menu stays. |
| AC-KIOSK-CONSOLE-BOOT | Console mode (start app set), host asleep: cold boot → the logo with the pulsing loader until Moonlight connects, then Big Picture; the Moonlight menu never appears (record power-on → stream). |
| AC-KIOSK-CONSOLE-WAKE | Console mode: every sleep (pad off, Home hold, host-away sleep, `systemctl suspend`) ends on the loading screen, and the pad wake shows it as the first picture, then Big Picture, with no menu in between (record pad on → stream). |
| AC-KIOSK-CONSOLE-MENU | Console mode: Start+Select+LB+RB in a stream or on the loading screen opens the menu, which stays until the next boot or wake; with the host off the loading screen shows "The PC is not answering. Press Start+Select+LB+RB for the menu." after `kiosk_start_host_wait_sec`; the app quitting on the host restarts it once, twice within 2 minutes opens the menu; two errors in a row open the menu. |

## Platform phase S3: agent host  [LOCAL] + [HW]

On the machine; the open checks are in the `tasks.md` of the OpenSpec changes `add-agent-host` and
`add-agent-toolchain`. Scope and order: [`roadmap.md`](roadmap.md). The AC-SKY-* criteria belong to the Skylab platform, not to MoonlightOS.

| ID | Criterion | How to check |
| --- | --- | --- |
| AC-SKY-GROUPS | Introducing the inventory groups alone reports `changed=0` on the running client, and the kiosk does not restart | [HW] the first playbook run after the groups are merged, with the unchanged private inventory |
| AC-SKY-PROFILE | A gaming-only and an agents-only inventory each apply only their own roles, and an agents-only run works on a clean Debian 13 machine | [LOCAL] `ansible/tests/test-profiles.py`; the run on a disposable machine |
| AC-SKY-AGENT-USER | The agent user cannot use sudo, read the kiosk user's home or the webhook URL, or reach a system container socket | [HW] |
| AC-SKY-EGRESS | As the agent user, also from a container: GitHub and a package registry answer; the TV, the gaming PC, Home Assistant, the router and IPv6 neighbours are refused | [HW] |
| AC-SKY-TOOLCHAIN | As the agent user, the checks of this repository and of the homelab repository run from fresh clones, without `sudo` and without credentials; a repository's own tool versions come first | [LOCAL] the pins, `ansible/tests/test-agent-tools.py`; [HW] the runs |
| AC-SKY-SSH-KEYS | Password logins are refused; the administrator and the agent user log in with keys; the kiosk user and root do not | [HW] |

## Platform phase S4: T3 Code and agents  [LOCAL] + [HW]

OpenSpec change `add-t3code`; how it works: [`t3code.md`](t3code.md).

| ID | Criterion | How to check |
| --- | --- | --- |
| AC-SKY-AGENT-GITHUB | Agents use a GitHub account of their own. A push to and a merge in the owner's repositories are refused. Commits, also on `main` after a merge, name the owner as author | [LOCAL] the names, `ansible/tests/render-platform.yml`; [HW] the rest |
| AC-SKY-T3-BOOT | After a reboot T3 Code answers on loopback before anyone logs in, and its port is closed from the network | [HW] |
| AC-SKY-T3-PERSIST | An agent task keeps running through an SSH logout, the TV going off, a gaming session starting and ending, and `moonlightos-maintenance on` and `off` | [HW] |
| AC-SKY-T3-REMOTE | From outside the house: VPN, port forward, a task that ends in a pull request, with no other network change | [HW] |
| AC-SKY-T3-UPDATE | An update keeps threads and settings, and the documented way back restores the data saved before it | [LOCAL] on a disposable machine; [HW] at the next release |
| AC-SKY-T3-REBOOT | What happens to a running thread after a reboot is recorded, not assumed | [HW] |

## Separate extensions (not part of the MVP)

| Extension | Notes |
| --- | --- |
| Custom installer ISO | Debian preseed or `live-build` with the playbook baked in. Only after the playbook is stable. |
| HDR | Needs HEVC Main10 decode (UHD 630 has it), the DRM renderer (Moonlight only sends HDR metadata to the display from the DRM renderer on Linux), 10-bit output through the DP→HDMI adapter at 4K60 (bandwidth limits: 4K60 10-bit needs 4:2:2/4:2:0 on HDMI 2.0), and HDR on the Sunshine side. Separate test plan. |
| MQTT | Publish kiosk state (menu/streaming/maintenance) and receive commands (restart kiosk, suspend). Useful with Home Assistant, but not required for phase 3. |
| LG remote control | Navigate Moonlight with the TV remote. Needs CEC (not available here) or an HA → client bridge that injects key events (uinput). |
| Xbox Wireless Adapter (`xone`) automation | Only if the receiver turns out to need it: DKMS, firmware, Secure Boot signing. |
| Unattended upgrades | Security updates without breaking the kiosk; pin/hold `moonlight-qt`. |

## Hardware verification register

Assumptions made in the repository that only the M720q can confirm. Update the status column after
the test.

| ID | Assumption | Where it is used | Status |
| --- | --- | --- | --- |
| HW-01 | The adapter's connector shows up as `DP-n`, offers 3840x2160@60, and Qt's default (preferred mode) picks it | `kiosk_eglfs_output_*` | passed 2026-12-08: connector `DP-1`, Qt's default output (`kiosk_eglfs_output_name` empty) runs 3840x2160 (KMS log), at 594 MHz with the HW-18 adapter |
| HW-02 | The iGPU is at PCI 00:02.0, so `/dev/dri/by-path/pci-0000:00:02.0-card` and `-render` exist | `kiosk_drm_device`, `moonlightos-diag` | passed 2026-12-08: the kiosk waits on the card's by-path device unit (order-kiosk-after-drm-device); nine boots without a DRM error |
| HW-03 | iHD (intel-media-va-driver 25.2) decodes HEVC Main 4K60 on UHD 630 with Moonlight 6.2.0 | `kiosk_libva_driver` | streams on 2026-12-07 and 2026-12-08 logged `Renderer 'EGL/GLES' with 'VAAPI' backend chosen`; the 10-minute AC-STREAM-* numbers are not recorded yet |
| HW-04 | EGL renderer vs DRM plane renderer: which one is smoother/faster | `kiosk_prefer_drm_renderer` | phase 1: EGL (about 7 ms lower rendering time, 0.6 % vs 3.7 % frames dropped for jitter, 4K60 HEVC 90 Mb/s); since 2026-12-09 DRM as a long-term trial after a hard freeze with EGL (see `group_vars/moonlight_clients.yml`) |
| HW-05 | HDMI audio passes through the active adapter; PCM `hdmi:CARD=PCH,DEV=n` | `hardware_alsa_hdmi_pcm` | open |
| HW-06 | The 2.4 GHz receiver works with the in-kernel `xpad` driver | role `hardware`, phase 3 wake | open |
| HW-07 | SDL's ALSA backend opens the default device (no PulseAudio/PipeWire running) with acceptable latency | `kiosk_sdl_audio_driver` | open |
| HW-08 | The logind session from `PAMName=moonlightos-kiosk` becomes active on seat0 and Qt/SDL get DRM master | kiosk unit | passed 2026-12-08: `moonlightos-diag` lists the kiosk session on seat0, tty1; Qt EGLFS holds the DRM master and SDL takes it over for the stream ("Captured Qt EGLFS DRM master fd") |
| HW-09 | `moonlight-qt pair` run by `moonlightos-pair` shows its dialog on tty1; the helper ends the pairing session once the host is paired (Moonlight itself keeps its result dialog open) | `moonlightos-pair` | open |
| HW-10 | Moonlight returns to the app grid after Start+Select+LB+RB and after network loss under KMSDRM | AC-KIOSK-* | open |
| HW-11 | cage 0.2.0 drives 3840x2160@60 by default (fallback only) | `kiosk_session: cage` | open |
| HW-12 | 80-150 Mb/s HEVC 4K60 stays within AC-STREAM-* on this network | bitrate ladder | open |
| HW-13 | With the kiosk started before the network link, Moonlight reaches manual and mDNS-discovered hosts once the link comes up, without a restart | kiosk unit ordering (AC-KIOSK-BOOT-OFFLINE) | open |
| HW-14 | The controller's receiver re-enumerates when the pad is switched on or off, and a wake-enabled USB root hub turns that into a wake from S3 | role `power` | passed by hand on the monitor, 2026-12-07; passed with the role on the TV, 2026-12-08 (pad wakes, 900 s pad sleep) |
| HW-15 | A pinned EDID (`drm.edid_firmware`) with 4K60 at 540 MHz keeps the menu and the stream at 540 MHz through a DP-to-HDMI cable that cannot carry 594 MHz | `hardware_edid_override_file` | passed on the LG TV, 2026-12-07 (menu and stream after a reboot); the stream still dropped out every few minutes through that cable. Pin retired on 2026-12-08 for the HW-18 adapter |
| HW-16 | The internal speaker is `plughw:CARD=PCH,DEV=0` (ALC233 Analog), the mixer has `Master` and `Speaker`, and a sound unit ordered after the sleep targets plays within 1 s of waking | `power_sound_*` | passed with the role, 2026-12-07: pad, power-button and RTC wake, boot, suspend, power-off, silent reboot, missing device (no display connected) |
| HW-17 | The controller reports Home as `BTN_MODE` and switches itself off when Home is held for about 5 s; its `event` device carries `ID_VENDOR_ID=3537`, `ID_MODEL_ID=1040` | `power_guide_*` | passed with the role, 2026-12-07: udev properties match, watcher per `event` device, hold → suspend 1.4 s after pad off. 2026-12-09 (`sleep-from-a-stream`): a pad that goes off during a stream keeps the client awake; a hold during a stream ends it and suspends 1-2 s after pad off |
| HW-18 | An active DP 1.2 to HDMI 2.0 adapter (UGREEN DP139) carries 4K60 at the standard 594 MHz timing to the LG TV, with its own EDID and a valid audio ELD, without a pinned EDID | hardware, no setting | menu stable after a reboot, 2026-12-08; long 4K60 stream with sound still to check |
| HW-19 | GRUB in BIOS mode on the M720q sees Esc from a USB keyboard during a 2 s hidden wait | `boot_grub_timeout_sec` | passed 2026-12-08: Esc and a held Shift both open the menu |
| HW-20 | Plymouth with the script theme draws the logo at 3840x2160 through the DP139 adapter, from the initramfs (i915 loaded there) | role `boot` | passed 2026-12-08: sharp, centred; i915 initialises 3.8 s after kernel start, Plymouth at 3.9 s |
| HW-21 | With Plymouth deactivated before the kiosk and quit after Moonlight's picture is on screen, the logo goes straight to the Moonlight menu, and tty1 still shows a login prompt in maintenance mode and after a crash loop | `boot_splash_retain` | `quit --retain-splash` alone failed on 2026-12-08 (Plymouth 24.004.60 removes its buffer, the plane goes black); the deactivate hand-off passed by hand the same day and with the role (#21): `plymouth-quit` waits about 1.7 s for Moonlight's picture, no black screen; the maintenance and crash-loop prompts show with a cursor |
| HW-22 | GRUB prints no visible text ("Welcome to GRUB!", "Loading Linux ...") on the TV in BIOS mode with the hidden menu | role `boot` | failed as first built ("Welcome to GRUB!", a second Lenovo logo from GRUB's graphics mode, "Loading Linux", a blinking VGA cursor); passed 2026-12-08 with `boot_grub_quiet` (text mode, `clear`, `quiet_boot="1"`, VGA cursor off) |
| HW-23 | The LG TV switches on from standby when the client broadcasts a magic packet for its MAC ("Turn on via Wi-Fi" on) | `power_events_tv_mac` (AC-POWER-TV-WAKE) | passed 2026-12-08: the TV switched on from standby after a cold boot and after a pad wake; the first packet left about 8.6 s after resume, about 5 s after the carrier came back (dhcpcd re-requests its lease first) |
| HW-24 | Time from resume to the first accepted `wake` event, with the wired link coming back after S3 | `power_events_retry_sec` (AC-POWER-NOTIFY) | open |
| HW-25 | `moonlight-qt stream <host> <app>` draws and streams under EGLFS on this client, started by `kiosk-session` (the same path `pair` already takes) | `kiosk_start_*` (AC-KIOSK-START-APP) | passed 2026-12-08: after a pad wake `kiosk-session` streamed Steam Big Picture under EGLFS (EGL/GLES + VAAPI on KMSDRM), with sound and controller, 13.5 s after resume; the menu came back after Start+Select+LB+RB |
| HW-26 | Time from the host's wake (magic packet) to Sunshine answering on TCP 47989, after a sleep of at least 30 minutes | `kiosk_start_host_wait_sec` (AC-KIOSK-START-APP-WAKE) | 2026-12-08: the host (Realtek RTL8125) does not answer ARP in S3, so routed packets need a permanent ARP entry on the gateway (homelab `ucg-runtime`); with it, after 44 min of sleep the host answered 19 s after the client's resume (about 10 s after the client's link came up) |
| HW-27 | Console mode on this client: the loading screen, the quiet `stream` launch and the menu on request, across a cold boot, every sleep path and errors | `kiosk_start_*`, Moonlight `6.2.0-1moonlightos5` (AC-KIOSK-CONSOLE-*) | passed 2026-12-09: cold boot with the PC asleep streamed 28.7 s after the kernel started (the PC answered after 18.0 s); every sleep path woke to the loading screen; menu combo, the 90 s message, a wrong app name (error, one retry, menu), maintenance mode and pairing as specified. Leaving Big Picture on this host shows the desktop and keeps the stream, so the host-ended path is covered only by the offline tests |
| HW-28 | "Sleep" in Big Picture: the client, then the TV, go to sleep `power_host_sleep_wait_sec` after the stream is lost, and the PC is not woken again | `power_host_sleep_*` (AC-POWER-HOST-SLEEP) | passed 2026-12-09 with 30 s, then with 10 s (site setting). The pad stays on and wakes the client when it is switched off (accepted by the owner) |
| HW-29 | With Windows and Bazzite as a dual boot on the host (one MAC, one IP, a Sunshine and a pairing each), console mode streams from whichever system runs and one magic packet wakes whichever is asleep | none; see `dual-boot-host.md` | 2026-12-14: Bazzite paired by DNS name with the Windows pairing kept; console mode streamed Steam Big Picture from Bazzite after a kiosk restart. Same day: the start app switched Bazzite from the desktop to Game Mode and the client reconnected by itself; the Game Mode picture needed Force Composite during the stream and Sunshine's VAAPI encoder (see `dual-boot-host.md`). Open: wake of each system from sleep, a Windows stream since, `host-sleep` with Bazzite |
