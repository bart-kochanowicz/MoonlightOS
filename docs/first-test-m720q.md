# First test on the Lenovo M720q (phase 1, manual vertical test)

Goal: prove on the real hardware, **before** any automation, that one stream works end to end:
4K60 output, HEVC hardware decode through VA-API, the renderer Moonlight actually uses, HDMI audio,
and the Xbox controller during a stream and after disconnecting. Write the results into
[`acceptance-test-report.md`](acceptance-test-report.md).

Everything here is done by hand over SSH plus one local session on the TV. Nothing in this procedure
needs the Ansible playbook. Commands marked `(client)` run on the Lenovo, `(controller)` on your
workstation.

Time needed: about 2-3 hours, most of it in steps 9-11.

## 0. What you need

- Lenovo M720q, active DP→HDMI 2.0 adapter, LG TV, wired Ethernet on the client VLAN.
- A USB keyboard for the installer and the first local login (not needed afterwards).
- The Xbox controller and its 2.4 GHz USB receiver.
- The Sunshine PC running, with its web UI reachable from your workstation.
- The Moonlight package built with `scripts/build-moonlight-deb.sh` (on any x86-64 Linux box with
  Docker), plus its SHA-256.
- Optional, for input lag: a phone that records slow motion (240 fps).

## 1. BIOS and TV settings

1. Update the M720q BIOS to the latest release from Lenovo support.
2. BIOS: leave the iGPU enabled (it is the only GPU). Note down the settings for "Wake on LAN" and USB
   wake; they are used after the MVP, do not change them yet.
3. LG TV: on the HDMI input used by the adapter enable **HDMI Ultra HD Deep Colour** (name differs by
   model year; on recent webOS it may sit directly under General, or be found with the search in All
   Settings). It is set **per input**: check the input number the client is on (the first digit of the
   EDID's "Source physical address" is the input, so 3 means HDMI 3). Without it the TV offers HDMI 1.4
   modes only (maximum TMDS clock 300-340 MHz), so 4K stops at 30 Hz.
4. LG TV: set the input icon to "PC" (Home Dashboard, edit inputs) or turn on **Just Scan** (Picture,
   aspect ratio settings). Without either the TV overscans and cuts off the edges of the Moonlight
   menu. Enable Game Optimizer / Game mode. Record which picture mode you used; it affects input lag.
5. LG TV with a soundbar or receiver on **HDMI eARC**: set the HDMI input audio format of the client's
   input to **PCM**, then unplug and replug the cable. Otherwise the TV can pass on an empty list of
   audio formats (`SAD count 0`, `eld_valid 0`) and the client has no sound (step 6).

## 2. Install Debian 13

1. Debian 13 netinst (amd64). In "Software selection" select **only** "SSH server" and "standard system
   utilities". No desktop environment.
2. Create an admin user with sudo (example: `tvadmin`; the installer rejects `admin` as a reserved
   name). Do not create the kiosk user; Ansible does that.
   Leave the **root password empty**: only then does the installer install `sudo` and add that user to
   the `sudo` group. If you did set a root password, `sudo` is not installed at all; fix it as root
   with `su -c 'apt install sudo && usermod -aG sudo tvadmin'`, then log out and in again. Without this,
   neither the `sudo` steps below nor `ansible-playbook --ask-become-pass` work.
3. Make sure APT has the `non-free-firmware` component (the installer adds it when it detects firmware
   needs). Check:

   ```sh
   (client) grep -rh "^Components\|^deb " /etc/apt/sources.list /etc/apt/sources.list.d/ 2>/dev/null
   ```

4. (controller) `ssh-copy-id tvadmin@<client-address>` and confirm `ssh tvadmin@<client-address>` works.

## 3. Install the test tools

```sh
(client) sudo apt update
(client) sudo apt install firmware-intel-graphics intel-media-va-driver vainfo libdrm-tests drm-info \
         intel-gpu-tools alsa-utils evtest joystick usbutils pciutils libqt6opengl6 fonts-noto-core curl
(client) sudo reboot
```

## 4. Display: confirm 4K 60 Hz is offered and set  [HW]

```sh
(client) for c in /sys/class/drm/card*-*; do echo "$c: $(cat $c/status 2>/dev/null)"; done
(client) cat /sys/class/drm/card*-DP-*/modes | head        # connector the adapter is on
(client) sudo modetest -M i915 -c | grep -E "^[0-9]+\s+[0-9]+\s+connected|3840x2160"
(client) sudo dmesg | grep -iE "i915|drm" | grep -iE "firmware|dmc|error"
```

Pass:

- One `DP-n` connector is `connected` (the adapter shows up as DisplayPort, not HDMI).
- Its mode list contains `3840x2160`, and `modetest` lists a `3840x2160` mode with refresh 60
  (often 59.94 and 60).
- The DMC firmware loaded without errors.

If 4K60 is offered but the picture drops out or flickers at 60 Hz while 30 Hz is stable, the DP to HDMI
link cannot carry the 594 MHz HDMI 2.0 rate. On the first TV test this was a 2 m "DP to HDMI 2.0 4K
60Hz" cable with the converter in the DP plug. Kaby Lake cannot send YCbCr 4:2:0 over DP, so the
options are:

- A short **active** DP 1.2 to HDMI 2.0 adapter (4K60 RGB/4:4:4, 18 Gbps, for example Club 3D
  CAC-1070/CAC-2070, Delock 62734, CalDigit or Belkin DP 1.2 to HDMI 2.0) and a certified Premium
  High Speed or Ultra High Speed HDMI cable of 1-2 m. Tested on 2026-12-08: a UGREEN DP139
  (0.2 m) with a high-speed HDMI cable runs the menu at the standard 594 MHz timing, stable and with
  a valid audio ELD; a long stream is still to be checked. It sends its own EDID (DisplayPort interface, 4K60 at 594 MHz, LPCM 2.0), so the TV's input settings
  still apply but no pin is needed.
- A slower 4K60 timing. The TV rejected CVT reduced blanking (533.25 MHz, vertical total 2222), but
  after the input settings above were right it accepted 540 MHz (CTA vertical timing, horizontal
  total 4000), and that cable carried it. A stream still dropped out every few minutes, and more
  often the longer it ran, so treat the pin as a stopgap. Keep the horizontal blanking at 160 pixels
  or more: at 529.2 MHz (80 pixels) the TV showed a picture but HDMI audio was gone. A Qt modeline
  alone is not enough: Moonlight switches the TV to the matching mode from the connector's list (594 MHz) when a stream starts, in full-screen
  and borderless mode alike. Only a mode list without the 594 MHz entries keeps it at 540 MHz.
  To get one, pin a modified copy of the TV's EDID:

  ```sh
  (client)     cat /sys/class/drm/card0-DP-1/edid > /tmp/tv.bin    # TV on, on its input, no pin active
  (controller) scp tvadmin@<client-address>:/tmp/tv.bin /tmp/tv.bin
  (controller) mkdir -p ansible/inventory/edid      # git-ignored
  (controller) scripts/make-tv-edid.py /tmp/tv.bin ansible/inventory/edid/<host>.bin
  ```

  Then set `hardware_edid_override_file: "{{ inventory_dir }}/edid/<host>.bin"` in
  `host_vars/<host>.yml`, run the playbook and reboot. Re-run the script after changing the TV's
  input settings or the TV; remove the setting when a better adapter carries the standard timing.
- Until one of those is in place, stay at or below the HDMI 1.4 rate (340 MHz) in `host_vars` for both
  the display (`kiosk_eglfs_output_mode`) and the stream (`kiosk_moonlight_settings` width, height,
  fps): 4K30 or 1080p120 (297 MHz) work, 1440p120 (498 MHz) does not.

Such converters can also hand out a generic 1920x1080 EDID (manufacturer `RGT`) when they fail to read
the TV; replug the cable rather than forcing a re-probe (`echo detect > .../status`).

Write down the connector (for example `card1-DP-1`). For Qt the same connector is called `DP1`
(type name plus id, no dash), which is what `kiosk_eglfs_output_name` expects if you need to force it.

## 5. VA-API: HEVC decode profiles  [HW]

```sh
(client) ls -l /dev/dri/by-path/
(client) vainfo --display drm --device /dev/dri/by-path/pci-0000:00:02.0-render
```

Pass:

- `Driver version: Intel iHD driver for Intel(R) Gen Graphics - 25.2.x`.
- `VAProfileHEVCMain : VAEntrypointVLD` is listed (needed for SDR). `VAProfileHEVCMain10 : VAEntrypointVLD`
  should also be there (needed for HDR later).
- `VAProfileH264High : VAEntrypointVLD` is listed (fallback codec).

If `vainfo` picks the wrong driver, retry with `LIBVA_DRIVER_NAME=iHD`. If iHD fails completely, test
`i965` (`sudo apt install i965-va-driver`, `LIBVA_DRIVER_NAME=i965`) and write down which one works.

## 6. Audio over the DisplayPort adapter  [HW]

```sh
(client) aplay -l                                   # card "PCH", several HDMI/DP devices (3, 7, 8, ...)
(client) grep -H -E "monitor_present|monitor_name" /proc/asound/card*/eld*
(client) aplay -L | grep -A1 "^hdmi:"
```

The ELD file that shows `monitor_present 1` and the LG name belongs to the right output. Then find the
matching PCM by ear (the TV speakers or AVR must play the test sound):

```sh
(client) speaker-test -D hdmi:CARD=PCH,DEV=0 -c 2 -t wav -l 2
(client) speaker-test -D hdmi:CARD=PCH,DEV=1 -c 2 -t wav -l 2
(client) speaker-test -D hdmi:CARD=PCH,DEV=2 -c 2 -t wav -l 2
```

If nothing plays, check the IEC958 switches with `amixer -c PCH scontents` and unmute with
`amixer -c PCH set 'IEC958',<n> on`, then `sudo alsactl store`.

Pass: "Front Left" and "Front Right" come out of the correct speakers. Write down the PCM (for example
`hdmi:CARD=PCH,DEV=1`). That value goes into `hardware_alsa_hdmi_pcm`.

For the manual test, make it the default device:

```sh
(client) printf 'pcm.!default { type plug; slave.pcm "hdmi:CARD=PCH,DEV=1" }\nctl.!default { type hw; card PCH }\n' \
         | sudo tee /etc/asound.conf
(client) speaker-test -c 2 -t wav -l 1               # should now play on the TV without -D
```

## 7. Xbox controller and receiver  [HW]

```sh
(client) lsusb                                       # note the receiver's VID:PID
(client) sudo dmesg | tail -n 30                     # driver that claimed it
(client) grep -B1 -A5 "js[0-9]" /proc/bus/input/devices
(client) sudo evtest                                 # pick the controller, press buttons and sticks
```

Decide by the USB ID:

| Receiver | Typical ID | Driver | Action |
| --- | --- | --- | --- |
| Xbox 360 Wireless Receiver (and many third-party 2.4 GHz Xbox-compatible pads) | `045e:0719` or a vendor ID with an XInput interface | `xpad` (in kernel) | Nothing to install. |
| Third-party pad whose receiver shows up as a wired Xbox controller | varies | `xpad` (in kernel) | Nothing to install. |
| GameSir pad with a 2.4 GHz receiver (seen: Nova Lite) | `3537:1040` in XInput mode; `3537:1041` in HID/Android mode; `3537:2106` while no pad is connected | `xpad` in XInput mode, `hid-generic` otherwise | Switch the pad to XInput (Xbox) mode; see its manual for the button combination. SDL has no Linux mapping for the HID mode. |
| Xbox Wireless Adapter (Xbox One/Series protocol, not Bluetooth) | `045e:02e6`, `045e:02fe`, `045e:02f9`, `045e:091e` | none in Debian's kernel | Needs the out-of-tree `xone` driver (DKMS, firmware from Microsoft, Secure Boot signing). Stop here and decide; this is outside the MVP automation. |

Pass: `evtest` shows all buttons, both sticks and both triggers, and a `jsN` handler exists.

## 8. Install Moonlight and check the network path to Sunshine

```sh
(controller) scp artifacts/moonlight-qt_6.2.0-1_amd64.deb tvadmin@<client-address>:/tmp/
(client)     sha256sum /tmp/moonlight-qt_6.2.0-1_amd64.deb          # must match the build output
(client)     sudo apt install /tmp/moonlight-qt_6.2.0-1_amd64.deb
(client)     ls /usr/lib/x86_64-linux-gnu/qt6/plugins/platforms/libqeglfs.so \
                /usr/lib/x86_64-linux-gnu/qt6/plugins/egldeviceintegrations/libqeglfs-kms-integration.so
```

Sunshine reachability across VLANs (UDP cannot be probed this simply; the stream test covers it):

```sh
(client) curl -s http://<sunshine-address>:47989/serverinfo | grep -oE "<(hostname|state|PairStatus)>[^<]*"
(client) for p in 47984 47989 48010; do timeout 3 bash -c "</dev/tcp/<sunshine-address>/$p" && echo "tcp/$p open"; done
```

If this fails, fix the UniFi firewall rules first: client VLAN → Sunshine host on TCP 47984, 47989,
48010 and UDP 47998-48000 (plus established/related return traffic).

## 9. First run on the TV: DRM/KMS session, EGL renderer  [HW]

Log in **locally on tty1** with the USB keyboard as `tvadmin`. A local login creates a logind seat session,
which gives this user access to the GPU, sound devices and the controller without root. Then:

```sh
(client, tty1) export QT_QPA_PLATFORM=eglfs QT_QPA_EGLFS_ALWAYS_SET_MODE=1 QT_QPA_EGLFS_HIDECURSOR=1 \
                      HAS_DESKTOP_ENVIRONMENT=0 GL_IS_SLOW=0 LIBVA_DRIVER_NAME=iHD SDL_AUDIODRIVER=alsa
(client, tty1) moonlight-qt 2>&1 | tee ~/moonlight-run1-egl.log
```

In a second terminal, over SSH, follow the log: `tail -f ~tvadmin/moonlight-run1-egl.log`.

1. **UI:** the Moonlight menu fills the TV, text is readable, the controller moves the focus.
   Check the mode the UI set: `sudo cat /sys/kernel/debug/dri/*/i915_display_info | grep -A3 "pipe A"`
   or `sudo modetest -M i915 -p | head -20`. If the UI is not 3840x2160@60, set
   `QT_QPA_EGLFS_KMS_CONFIG` to a file with `{"device": "/dev/dri/by-path/pci-0000:00:02.0-card", "outputs": [{"name": "DP1", "mode": "3840x2160@60"}]}`.
2. **Settings** (gamepad or keyboard): Resolution 4K, 60 FPS, video bitrate **90 Mb/s**, display mode
   Full-screen, V-Sync on, frame pacing off, video codec **HEVC**, video decoder **Force hardware decoding**,
   HDR off, audio Stereo. Turn HDR off on the host display too, or let Sunshine switch it per client
   request: an HDR host desktop streamed as SDR looks washed out and too bright, while the Moonlight
   menu itself looks normal.
3. **Add the host:** if Sunshine appears automatically, select it. If not (mDNS does not cross VLANs),
   use "Add PC manually" and type the Sunshine IP with the keyboard.
4. **Pair:** select the host, Moonlight shows a PIN, enter it in the Sunshine web UI → PIN.
5. **Stream:** select Desktop (or a game). During the stream:
   - Select+LB+RB+X (or Ctrl+Alt+Shift+S) shows the statistics overlay. Read the
     "Video stream: 3840x2160 60.00 FPS (Codec: HEVC)" line, the decoder line and
     "Average decoding time".
   - Over SSH: `sudo intel_gpu_top` → the **Video** engine must be busy (non-zero) while streaming.
     If Video stays at 0 % and the CPU is high, decoding is in software.
   - Sound plays on the TV.
   - The controller works in the game or desktop (sticks, triggers, buttons, vibration if available).
6. **Disconnect from the pad:** press **Start+Select+LB+RB**. Moonlight must return to the app grid
   of the host and the controller must still navigate the menu. Start the stream again and quit it the
   same way once more.
7. Quit the stream first (Start+Select+LB+RB), then exit Moonlight from the SSH session with
   `pkill -INT moonlight-qt`. During a stream it ignores the signal. Ctrl+C on tty1 does not reach it
   while Qt owns the keyboard.

Check the log:

```sh
(client) grep -E "EGLFS|KMSDRM|Initialized VAAPI|Using VAAPI|Renderer '|Global video stats" -A0 ~/moonlight-run1-egl.log
(client) grep -A16 "Global video stats" ~/moonlight-run1-egl.log
```

Pass: `Using VAAPI accelerated renderer on KMSDRM`, `Renderer 'EGL/GLES' with 'VAAPI' backend chosen`,
codec HEVC at 3840x2160, and a "Global video stats" block per stream.

## 10. Same stream, direct DRM plane renderer  [HW]

Repeat step 9.5 (same host, same app, same bitrate, same scene) with `GL_IS_SLOW=1`:

```sh
(client, tty1) GL_IS_SLOW=1 moonlight-qt 2>&1 | tee ~/moonlight-run2-drm.log
```

Expected: `Renderer 'DRM' with 'VAAPI' backend chosen`. If it falls back to `EGL`, note the reason from
the log lines just before. Compare both runs in the report table (decode time, frame queue delay,
rendering time, dropped frames, visible stutter). Pick the default for `kiosk_prefer_drm_renderer`.

## 11. Measurement run (10 minutes)  [HW]

With the better renderer from step 10:

1. Stream for 10 minutes. Use content with constant motion: a game with a slow camera pan, or
   `https://www.testufo.com/` full screen in a browser on the host.
2. Watch for stutter, tearing, audio dropouts. Write down what you see and when.
3. End the stream with Start+Select+LB+RB and copy the "Global video stats" block into the report:
   average decoding time, frames dropped by network, frames dropped due to jitter, average frame queue
   delay, average rendering time, rendering frame rate.
4. **Input lag, measured separately** (optional in phase 1, required before closing the MVP): film the
   controller and the TV at 240 fps, press a button that causes an immediate on-screen change (for
   example jump, or a menu open on the host), count frames from the button press to the first change.
   20 presses, report median and 90th percentile in ms. This is end-to-end lag (controller, host,
   encode, network, decode, display) and must not be mixed with the decode time from step 3.

## 12. Optional: lightweight graphical session (cage)

Only needed if step 9 or 10 shows a problem with the image, decoding or the controller.

```sh
(client) sudo apt install cage
(client, tty1) env -u QT_QPA_PLATFORM HAS_DESKTOP_ENVIRONMENT=0 LIBVA_DRIVER_NAME=iHD SDL_AUDIODRIVER=alsa \
               cage -s -- moonlight-qt 2>&1 | tee ~/moonlight-run3-cage.log
```

Repeat step 11 with the same content and compare. Expected log: `Detected Wayland` and
`Renderer 'EGL/GLES' with 'VAAPI' backend chosen`. Check with `modetest` that cage drives 3840x2160@60.

## 13. Collect and decide

```sh
(controller) mkdir -p test-results && scp 'tvadmin@<client-address>:~/moonlight-run*.log' test-results/
```

`test-results/` is ignored by Git (logs contain addresses). Fill in
[`acceptance-test-report.md`](acceptance-test-report.md), then set in `ansible/inventory/host_vars/` or
`group_vars/`:

- `hardware_alsa_hdmi_pcm` from step 6,
- `kiosk_prefer_drm_renderer` from step 10,
- `kiosk_eglfs_output_name` only if step 9.1 needed a forced mode,
- `kiosk_session: cage` only if step 12 was needed and better.

Then move to phase 2 (Ansible, autostart) in [`implementation-plan.md`](implementation-plan.md).
The manual pairing data stays in `~tvadmin/.config`, so phase 2 pairs again for the kiosk user.
