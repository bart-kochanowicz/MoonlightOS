# Diagnostic checklist

Start with the full report, then go to the section that fails:

```sh
ssh tvadmin@<client>
sudo moonlightos-diag | less          # read-only report of everything below
sudo moonlightos-maintenance status
```

To work on the client without the kiosk fighting you for the screen:

```sh
sudo moonlightos-maintenance on       # kiosk stopped (also after reboot), login prompt on tty1
sudo moonlightos-maintenance off      # kiosk back
```

## 1. Kiosk does not start or keeps restarting

```sh
systemctl status moonlight-kiosk
journalctl -b -u moonlight-kiosk -n 30 --no-pager      # starts, stops, restarts
# Moonlight's own output: the kiosk runs in a logind session scope, so find it by identifier.
journalctl -b -t moonlight-kiosk -n 100 --no-pager
journalctl -b -t moonlight-kiosk -o cat | grep -E "moonlightos:|qt.qpa|EGLFS|KMSDRM|Could not|failed|denied"
loginctl list-sessions; loginctl session-status <id>   # user moonlight, seat0, tty1, State: active
```

- [ ] `moonlightos: session=kms ...` line is present: the launcher ran. If not, check `ExecStart` and
      `/etc/moonlightos/kiosk.env`.
- [ ] No `Could not open DRM device` / `Permission denied` on `/dev/dri/card*`: the logind session must be
      active on seat0. If it is not, check `/etc/pam.d/moonlightos-kiosk`, that `libpam-systemd` is
      installed, and that nothing else (getty with autologin, another compositor) holds tty1 or DRM master.
- [ ] `Could not open DRM device ... (No such file or directory)` once at boot, then a normal start: the
      kiosk started before i915 created the card. The unit waits for the card's device unit; check that
      `systemctl list-dependencies moonlight-kiosk.service` lists `dev-dri-by\x2dpath-...card.device` as
      active and that `udevadm info /dev/dri/card0 | grep TAGS` has `systemd`. If not, check
      `/etc/udev/rules.d/70-moonlightos-drm.rules` and run the playbook again.
- [ ] No `Could not find the EGLFS integration plugin` / `could not load the Qt platform plugin "eglfs"`:
      `libqt6opengl6` must be installed (`ls /usr/lib/x86_64-linux-gnu/qt6/plugins/platforms/libqeglfs.so`).
- [ ] Unit is `failed` after 5 starts: fix the cause, then `sudo systemctl reset-failed moonlight-kiosk`
      and `sudo moonlightos-maintenance off`.
- [ ] Run it by hand to see everything at once (as the kiosk user, in its own session):
      `sudo moonlightos-maintenance on`, log in on tty1 as `tvadmin`, then
      `set -a; . /etc/moonlightos/kiosk.env; set +a; moonlight-qt`.
- [ ] More Qt detail: `kiosk_extra_env: {QT_LOGGING_RULES: "qt.qpa.*=true"}`; more SDL detail:
      `SDL_LOGGING: "*=debug"` (or the equivalent for the bundled SDL version).

## 2. HDMI output, 4K and 60 Hz

```sh
for c in /sys/class/drm/card*-*; do echo "${c##*/}: $(cat $c/status 2>/dev/null)"; done
cat /sys/class/drm/card*-DP-*/modes
sudo modetest -M i915 -c | less          # connectors, modes with refresh rates
sudo modetest -M i915 -p | head -20      # what the CRTC is driving right now
sudo cat /sys/kernel/debug/dri/*/i915_display_info
sudo dmesg | grep -iE "i915|drm|dp|link train"
```

- [ ] The DisplayPort connector is `connected`. If not: adapter seated, TV on the right input, try the
      other DP port.
- [ ] `3840x2160` with refresh 60 is in the list. If only 30 Hz: enable HDMI Ultra HD Deep Colour on the
      LG input the client is on (the first digit of the EDID's source physical address is the input
      number), then replug; check the adapter is HDMI 2.0 (active, 4K60 rated); try another cable.
- [ ] Picture cut off at the edges: the TV overscans; set the input icon to PC or turn on Just Scan.
- [ ] 4K60 drops out or flickers while 4K30 is stable: the adapter or cable cannot carry 594 MHz; see
      `first-test-m720q.md` step 4. Until the adapter is replaced, pin a mode at or below 340 MHz
      (4K30, 1080p120) in `host_vars` for both the display and the stream; Moonlight's full-screen
      mode switches the TV to the stream's resolution.
- [ ] A pinned EDID is in use (`drm.edid_firmware` in `/proc/cmdline`): the mode list comes from
      `/usr/lib/firmware/edid/moonlightos-tv.bin`, not from the TV, so TV setting changes are not
      seen. To read the TV again, empty `hardware_edid_override_file`, run the playbook and reboot,
      then make a new file with `scripts/make-tv-edid.py`.
- [ ] The mode list is 1920x1080 only and `edid-decode` shows manufacturer `RGT`: the converter failed
      to read the TV and handed out its own EDID; replug the cable (TV end first, then the client).
- [ ] The CRTC is actually at 3840x2160@60 while in the menu and while streaming. If Qt picked another
      mode: set `kiosk_eglfs_output_name` (Qt name, e.g. `DP1`) and `kiosk_eglfs_output_mode: "3840x2160@60"`.
- [ ] Link training errors in `dmesg` at 4K60 only: adapter or cable bandwidth issue.
- [ ] Last resort to force the kernel mode: kernel parameter `video=DP-1:3840x2160@60`.

## 3. VA-API and the decoder Moonlight actually uses

```sh
vainfo --display drm --device /dev/dri/by-path/pci-0000:00:02.0-render
journalctl -b -t moonlight-kiosk -o cat | grep -E "VAAPI|Renderer '|decoder|software"
sudo intel_gpu_top                       # during a stream: "Video" engine must be busy
```

- [ ] `vainfo`: iHD driver, `VAProfileHEVCMain : VAEntrypointVLD`.
- [ ] Log: `Initialized VAAPI ...`, `Using VAAPI accelerated renderer on KMSDRM`,
      `Renderer 'EGL/GLES' with 'VAAPI' backend chosen` (or `'DRM'` with `GL_IS_SLOW=1`).
- [ ] With "Force hardware decoding" Moonlight refuses to stream instead of silently decoding in software.
      If it refuses: wrong driver (`LIBVA_DRIVER_NAME`), missing `intel-media-va-driver`, or no access to
      `/dev/dri/renderD*` (session/groups).
- [ ] `intel_gpu_top` Video engine at 0 % and high CPU in `top` = software decode, not acceptable.
- [ ] Stats overlay during the stream: Select+LB+RB+X (keyboard Ctrl+Alt+Shift+S).
- [ ] End-of-stream numbers: `journalctl -b -t moonlight-kiosk -o cat | grep -A16 "Global video stats"`.

## 4. Audio over HDMI

```sh
aplay -l
grep -H -E "monitor_present|monitor_name" /proc/asound/card*/eld*
cat /etc/asound.conf
speaker-test -c 2 -t wav -l 1            # uses the default device from /etc/asound.conf
amixer -c PCH scontents | grep -A3 IEC958
```

- [ ] One ELD file shows `monitor_present 1` and the LG name, so the TV is seen on an audio-capable
      output. `monitor_present 1` with `eld_valid 0` and the kernel's `SAD count 0` (with drm debug)
      means the TV listed no audio formats, typical with a soundbar on HDMI eARC: set the TV's HDMI input
      audio format to PCM for that input and replug the cable. ELD file numbers do not map 1:1 to PCM numbers: confirm the PCM `hdmi:CARD=PCH,DEV=n`
      (n counts HDMI/DP PCMs from 0 in `aplay -L` order) with `speaker-test -D ...` for each n.
- [ ] `hardware_alsa_hdmi_pcm` matches that PCM; re-run the playbook after changing it.
- [ ] IEC958 switch for that output is `on`; store with `sudo alsactl store`.
- [ ] `speaker-test` works but the stream is silent: the kiosk log must not show SDL audio errors;
      `SDL_AUDIODRIVER=alsa` must be in `/etc/moonlightos/kiosk.env`; no other process may hold the
      PCM (`fuser -v /dev/snd/*`).
- [ ] Sound only after a few seconds or crackling: the TV's audio sync / passthrough settings, or try
      5.1 later; note it in the report.

## 5. Controller

```sh
lsusb                                    # receiver VID:PID
sudo dmesg | grep -iE "xpad|xone|usb .*: new|input:"
grep -B1 -A5 "js[0-9]" /proc/bus/input/devices
ls -l /dev/input/by-id/
getfacl /dev/input/js0 /dev/hidraw*      # user moonlight should have an ACL entry or the input group
sudo evtest                              # raw events
id moonlight                             # groups: video render input audio
```

- [ ] The receiver is claimed by a driver (`xpad`, or `xone` for the Xbox Wireless Adapter).
      `045e:02e6`/`02fe`/`02f9`/`091e` without a driver means the Xbox Wireless Adapter: needs `xone`.
- [ ] The controller has a `jsN` handler and an `event` node, and `evtest` shows buttons/axes.
- [ ] Moonlight's menu reacts. If `evtest` works but Moonlight does not: check the device ACL/group, and
      look for SDL controller mapping messages in the kiosk log.
- [ ] After disconnecting a stream (Start+Select+LB+RB) the menu still reacts.
- [ ] Re-plug the receiver and check it is picked up again without restarting Moonlight.

## 6. Sunshine host not found or not reachable (VLANs)

```sh
. /etc/moonlightos/moonlightos.conf; echo "$SUNSHINE_HOST"
curl -s http://<sunshine-address>:47989/serverinfo | grep -oE "<(hostname|state|PairStatus)>[^<]*"
for p in 47984 47989 48010; do timeout 3 bash -c "</dev/tcp/<sunshine-address>/$p" && echo "tcp/$p open"; done
ip route get <sunshine-address>
```

- [ ] Automatic discovery uses mDNS, which stays inside one VLAN. Across VLANs either enable the UniFi
      mDNS reflector for both networks, or add the host manually:
      - with a keyboard: Moonlight → "Add PC manually" → Sunshine IP;
      - without a keyboard: `sudo moonlightos-pair <sunshine-address>` (adds and pairs in one go; enter
        the printed PIN in the Sunshine web UI). It returns by itself when the host is paired, after a
        wrong PIN, or after 10 minutes (`MOONLIGHTOS_PAIR_TIMEOUT=<seconds>` changes that); exit code 0
        means paired. Its log: `journalctl -b -t moonlightos-pair`.
- [ ] UniFi firewall: client VLAN → Sunshine host, TCP 47984, 47989, 48010 and UDP 47998, 47999, 48000;
      return traffic allowed (established/related).
- [ ] `serverinfo` answers but the stream fails right after starting: UDP is blocked. Test from the
      client during a stream attempt with `sudo tcpdump -ni any udp portrange 47998-48010`.
- [ ] Two systems on one PC (dual boot) with the same address: pairing the second one by IP times
      out with `Found unexpected PC` in its log. Pair it by a DNS name instead; see
      [`dual-boot-host.md`](dual-boot-host.md).
- [ ] Host shows as paired on Sunshine but Moonlight says unpaired: the kiosk user has its own config;
      pair again as the kiosk user (`moonlightos-pair`).

### Console mode: loading screen, start app, menu

```sh
journalctl -b -t moonlightos-console                # states: loading, host answers, stream ended, menu
journalctl -b -t moonlight-kiosk | grep "start app" # kiosk-session: streaming, outcome
cat /run/moonlightos/kiosk/mode /run/moonlightos/kiosk/outcome
systemctl status moonlightos-console moonlight-kiosk
grep -E 'MOONLIGHTOS_(START|CONSOLE)' /etc/moonlightos/kiosk.env
# App names exactly as Moonlight sees them; offscreen, so the running kiosk keeps the display:
sudo -u moonlight -H QT_QPA_PLATFORM=offscreen moonlight-qt list <host>
# Open the menu by hand (it stays until the next boot or wake):
sudo systemctl stop moonlightos-console
echo menu | sudo -u moonlight tee /run/moonlightos/kiosk/mode
sudo systemctl start moonlight-kiosk
```

- [ ] No `moonlightos-console` log at all: `kiosk_start_host` or `kiosk_start_app` is empty, or both
      `kiosk_start_on_boot` and `kiosk_start_on_wake` are false, so console mode is off and the
      kiosk shows the menu as before.
- [ ] The loading screen stays and says the PC is not answering: the host did not wake in
      `kiosk_start_host_wait_sec`. The client keeps sending Wake-on-LAN (with `kiosk_start_host_mac`)
      and starts the app once the host answers. Check Wake on Magic Packet on the host and the
      gateway's ARP entry for a host on another VLAN. Start+Select+LB+RB opens the menu meanwhile.
- [ ] A black screen instead of the logo: `boot_splash_enabled` is false (no Plymouth, so no loading
      screen), or `moonlightos-splash show` failed (the console log says so).
- [ ] The app starts again and again, then the menu: `outcome host-ended` twice within 2 minutes (the
      app quits on the host) or `error` twice in a row. For errors, the app name does not match the
      `list` output exactly, or `kiosk_start_host` is not how Moonlight knows the host (pair it under
      that address with `moonlightos-pair`).
- [ ] `hit its start limit; leaving the screen to the login prompt`: the kiosk unit hit its start limit; fix the
      cause, then `sudo systemctl reset-failed moonlight-kiosk` and `sudo systemctl restart
      moonlightos-console`.
- [ ] Moonlight asks whether to quit another app: something else runs on the host. Quit it to stream
      the start app; cancelling counts as an error.
- [ ] After a new Moonlight package the launch still looks like the old one (grey frame, Moonlight's
      own text, screens sliding): Qt is running compiled QML from its disk cache, because every
      MoonlightOS revision has the same timestamp. The playbook clears it on each install; after a
      manual `apt install` run `sudo rm -rf "/home/moonlight/.cache/Moonlight Game Streaming
      Project/Moonlight/qmlcache"` and `sudo systemctl restart moonlightos-console`
      (`docs/moonlight-qt-on-debian.md`).

## 7. Stutter, dropped frames, latency

- [ ] Compare "Frames dropped by your network connection" (network/Wi-Fi/switch) with "Frames dropped due
      to network jitter" (late frames) and "Average decoding time" (client decoder).
- [ ] Network drops > 0.1 % on a wired link: check link speed (`ethtool <if>` → 1000Mb/s full), UniFi
      port errors, inter-VLAN routing load on the gateway (inter-VLAN traffic at 150 Mb/s is routed).
- [ ] Decode time high: confirm hardware decode (section 3); try `kiosk_prefer_drm_renderer` the other way.
- [ ] Regular stutter with good numbers: V-Sync/frame pacing settings, TV motion processing off,
      TV in Game mode, host frame rate locked at 60.
- [ ] Input lag: measure separately (240 fps camera), see the report template.

## 8. Client does not sleep or wake

```sh
journalctl -b -t moonlightos-pad-sleep            # each decision: counting, blocked, suspending
systemctl status moonlightos-pad-sleep            # running = counting down or blocked
cat /sys/bus/usb/devices/usb*/power/wakeup        # every root hub must say "enabled"
lsusb | grep -i <vendor>                          # receiver ID with the pad on and off
journalctl -b -k | grep -E "PM: suspend|Waking up from"
```

- [ ] Never sleeps, and `systemctl is-enabled suspend.target` says `masked`: `power_always_on` is
      true, which is meant to keep it awake. Set it to false and run the playbook to sleep again.
- [ ] Does not sleep: the log says why (stream running, maintenance mode, SSH session). An open SSH
      login blocks it on purpose; log out. If the log is empty, the receiver's ID with the pad on does
      not match `power_pad_usb_vendor` / `power_pad_usb_product`.
- [ ] Sleeps but does not wake with the pad: a root hub shows `disabled` (rule not applied:
      `sudo udevadm trigger --action=add --subsystem-match=usb --sysname-match='usb*'`), or the BIOS
      cuts USB power in S3 (enable USB wake, disable ErP). The receiver must change its ID when the pad
      is switched on; a model that does not re-enumerate cannot wake the client this way.
- [ ] Wakes again right away: something else on USB changed state; check `journalctl -b -k` around
      the wake for `usb` lines. After "Sleep" in Big Picture the pad is still on; switching it off
      (or its own power-off timer) changes the receiver's ID and wakes the client. In console mode the
      client then wakes the PC too, and sleeps again after `power_pad_sleep_grace_sec`. Known and
      accepted (2026-12-09).
- [ ] After wake the TV stays black: the display path did not come back; `sudo systemctl restart
      moonlight-kiosk` (in console mode `sudo systemctl restart moonlightos-console`) and note it in
      the report (AC-POWER-RESUME).

### No power sound

```sh
aplay -l | grep -i analog                          # internal speaker: card PCH, device 0 (ALC233 Analog)
amixer -c PCH scontrols                            # Master, Speaker, ... (codec dependent)
sudo systemctl start moonlightos-wake-sound.service
journalctl -b -u moonlightos-wake-sound            # after boot and resume
journalctl -b -1 -u moonlightos-sleep-sound        # before the last suspend or power-off
ls /etc/systemd/system/{suspend,sleep,poweroff,multi-user}.target.wants/ | grep sound
```

- [ ] Silent on a manual start: play it as root with
      `aplay -D plughw:CARD=PCH,DEV=0 /usr/local/share/moonlightos/sounds/power.wav`. If that plays,
      the names in `power_sound_mixer` do not match this codec; if not, `power_sound_device` is wrong.
- [ ] Plays by hand but not on a transition: the unit is not linked into that target's `.wants/`
      (check the `power_sound_on_*` switch and re-run the playbook).
- [ ] Too loud or too quiet: change the percentages in `power_sound_mixer`. Headphones plugged into
      the front jack mute the speaker (`Auto-Mute Mode`).
- [ ] The start of the beep is cut off after resume: the codec was still powering up; lengthen the
      leading silence (`PAD`) in `scripts/make-power-sound.py`, regenerate, re-run the playbook.
- [ ] A reboot is silent on purpose; only power-off plays the sound.

### Home hold does not put the client to sleep

```sh
systemctl list-units 'moonlightos-pad-guide@*'     # one instance while the pad is on
journalctl -b -t moonlightos-pad-guide             # "Home held for 3 s: asking for a suspend ..."
journalctl -b -t moonlightos-pad-sleep             # "Home was held ... suspending as soon as ..."
udevadm info /dev/input/by-id/*event-joystick | grep -E "ID_VENDOR_ID|ID_MODEL_ID"
```

- [ ] No watcher instance with the pad on: the udev properties do not match
      `power_pad_usb_vendor` / `power_pad_usb_product`, or `power_guide_sleep_enabled` is false.
- [ ] The watcher logs the hold but the client stays awake: `pad-sleep` says why (maintenance mode,
      SSH session). The request is only honoured if the pad goes off within 15 s of the hold. During
      a stream it first logs "Ending the stream for the Home-button request" and restarts the kiosk;
      "A stream is still running ... not suspending" means the stream did not end within 20 s, and
      the client then waits as for a pad that switched off by itself (a stream blocks that wait).
- [ ] The pad does not switch itself off when Home is held: then nothing happens on purpose (a
      suspend with the pad on would be undone the moment it is switched off). Switch it off by hand.

### Client does not sleep (or sleeps) when the PC goes away

```sh
systemctl status moonlightos-host-sleep.service    # active while kiosk_sunshine_host is set
journalctl -b -t moonlightos-host-sleep             # one line per lost stream and what came of it
journalctl -b -t moonlight-kiosk | grep 'Connection terminated'
```

- [ ] No "Stream lost" line after the PC went to sleep: Moonlight did not log
      `Connection terminated: <code>` with a code other than 0. A code of 0 ("The host ended the
      stream") is a graceful end, and a quit from the controller logs nothing; neither suspends.
- [ ] "answers again after N s; staying awake": the PC was still up (it accepted or refused TCP
      47989) within `power_host_sleep_wait_sec`. A refused port counts as up, so a PC whose Sunshine
      crashed keeps the client awake.
- [ ] "but not suspending: ...": maintenance mode or an SSH session blocked it, as for pad sleep.
- [ ] The client slept after a PC restart or a network outage during a stream: expected when the
      host stays silent for the whole wait. Raise `power_host_sleep_wait_sec` or set
      `power_host_sleep_enabled: false`.

### TV or host does not wake with the client

```sh
journalctl -b -t moonlightos-power-events          # tv packets, wake attempts and their result
journalctl -b -1 -t moonlightos-power-events       # the sleep event before the last suspend or power-off
systemctl list-units 'moonlightos-power-events*' --all
ls /etc/systemd/system/{sleep,suspend,multi-user}.target.wants/ | grep power-events
sudo systemctl start moonlightos-power-events-resume.service   # tv and wake by hand
```

- [ ] No log lines at all: `power_events_url` and `power_events_tv_mac` are empty, so no unit is
      installed. Set them in `host_vars` and re-run the playbook.
- [ ] `wake: attempt N ... failed`: the line names the error (`HTTP 404`, `certificate verify
      failed`, `Name or service not known`, `timed out`). A certificate error means Home Assistant's
      certificate does not verify against the system store; a redirect counts as a failure, so use the
      final `https://` URL.
- [ ] `wake: event accepted` but nothing happens: Home Assistant accepts every webhook ID. Check the
      automation's trace in Home Assistant, and that the ID in `host_vars` matches its trigger.
- [ ] TV stays off although the log shows `tv: magic packet ... broadcast`: network wake is off on the
      TV ("Turn on via Wi-Fi"), the MAC is the wrong one (a Wi-Fi TV wants its Wi-Fi MAC), or the TV
      is not on the client's network. Test from a laptop on the same network with any WoL tool.
- [ ] TV on but on the wrong input: the source name in the automation does not match the TV's
      `source_list` in Home Assistant.
- [ ] Host stays asleep: the host's adapter needs Wake on Magic Packet, and for a unicast packet
      from another VLAN also ARP offload. A host that wakes after a short sleep but not after 30
      minutes has lost its ARP entry on the gateway. See `docs/home-assistant.md`, "Prerequisites".
- [ ] A reboot sent a `sleep` event: `systemctl list-jobs` did not show the reboot job in time.
      Harmless (TV off and on again); note it in the report.

## 9. Boot screen, GRUB menu and rescue

The GRUB menu is hidden (role `boot`). To get it, press **Esc** (or F4, or hold Shift) on a USB
keyboard during the `boot_grub_timeout_sec` wait (2 s) right after the Lenovo logo. Pressing Esc a
few times from power-on is fine. With `boot_grub_quiet` (default) GRUB stays in text mode, so the
menu is Debian's plain text menu.

Expected picture on a cold boot: Lenovo logo → black (the TV syncs) → at most a flash of "GRUB
loading" / "Welcome to GRUB!" (printed before GRUB reads its configuration) → black (sync to 4K when
i915 starts) → MoonlightOS logo → Moonlight menu, with no blinking cursor.

How the logo reaches Moonlight: the kiosk runs `plymouth deactivate` first (Plymouth drops DRM
master, its picture stays), Moonlight replaces the picture without a mode set, and
`plymouth-quit.service` quits Plymouth only once no plane shows Plymouth's buffer (`plymouth-handoff-wait`,
at most 10 s). Quitting Plymouth while its picture is on screen disables the plane: that is a black
screen. The cursor is off during boot: GRUB switches off the VGA hardware cursor (`outb` in the
clear script) and Linux keeps it off (`vt.global_cursor_default=0`); `moonlightos-cursor.service`
turns the default back on afterwards, so login prompts on tty1 have one.

```sh
cat /proc/cmdline                          # normal boot: ... quiet splash loglevel=3 vt.global_cursor_default=0
cat /etc/default/grub.d/moonlightos-boot.cfg   # GRUB_TERMINAL=console with boot_grub_quiet
grep -n '^quiet_boot' /etc/grub.d/10_linux     # "1" with boot_grub_quiet, Debian ships "0"
sh /etc/grub.d/06_moonlightos_clear           # clear, insmod iorw, outb 0x3d4 0x0a, outb 0x3d5 0x20
grep -n '^TTYReset' /etc/systemd/system/moonlight-kiosk.service   # no (kiosk_tty_reset: false)
plymouth-set-default-theme                 # moonlightos
lsinitramfs /boot/initrd.img-$(uname -r) | grep -E "themes/moonlightos|i915.ko"
systemctl cat plymouth-quit.service        # drop-in moonlightos-retain.conf: after the kiosk, hand-off wait
journalctl -b -o short-monotonic -u plymouth-quit.service -u moonlight-kiosk.service -u moonlightos-cursor.service
sudo grep -A3 'plane\[' /sys/kernel/debug/dri/0/state | grep 'allocated by'   # who owns the picture
cat /sys/module/vt/parameters/global_cursor_default                         # 1 after the boot
```

Rescue at the machine, from the GRUB menu:

- **Recovery entry** ("Advanced options for Debian" → "(recovery mode)"): boots with all boot text
  (no `splash`). It asks for the root password; with a locked root account it may not give a shell.
- **Edited kernel line**, which works with a locked root account: select the normal entry, press
  `e`, on the `linux` line delete `splash`, both `quiet` (the line has Debian's and the role's) and
  `loglevel=3`, add `systemd.mask=moonlight-kiosk.service`, then
  Ctrl-X. The boot text is shown, the kiosk does not start, and tty1 has a login prompt for the
  admin user (`sudo` works). The change is for this boot only.
- Over SSH, `sudo moonlightos-maintenance on` does the same for every boot until `off`.

- [ ] No menu with Esc: the key was pressed too late or the keyboard is not seen by GRUB. Raise
      `boot_grub_timeout_sec` (1-10), or set `boot_grub_menu_hidden: false`, run the playbook and
      reboot (through SSH).
- [ ] Text instead of the logo: `splash` missing from `/proc/cmdline`, the theme not in the initramfs
      (`update-initramfs -u`), or i915 not loaded from the initramfs (`lsinitramfs`, above).
- [ ] No login prompt on tty1 after booting in maintenance mode: `systemctl status
      moonlightos-maintenance-getty.service` (it starts `getty@tty1` after the kiosk was skipped;
      the kiosk's `Conflicts=` keeps getty out of the boot otherwise).
- [ ] The logo stays on the TV and the login prompt on tty1 (maintenance mode, crash loop) is not
      shown: set `boot_splash_retain: false` and run the playbook; Plymouth then quits before the
      kiosk starts (with a black gap). Over SSH everything keeps working either way.
- [ ] A login prompt without a cursor: `global_cursor_default` is still 0, so
      `moonlightos-cursor.service` did not run (`systemctl status moonlightos-cursor`).
- [ ] "Loading Linux ..." is back on a normal boot: a `grub-common` update replaced
      `/etc/grub.d/10_linux` (a conffile; dpkg may have asked). Run the playbook again; it sets
      `quiet_boot="1"` on the new file. If Debian changed that line, the task matches nothing and the
      messages stay; that is cosmetic.
- [ ] A black screen between the logo and the Moonlight menu: `journalctl -b -u plymouth-quit`
      shows whether the hand-off wait gave up after 10 s; check the kiosk unit has
      `TTYReset=no` and `ExecStartPre=… plymouth deactivate`. Run-time KMS logs:
      `echo 0x14 | sudo tee /sys/module/drm/parameters/debug`, then look for "Disabling
      [PLANE" in `journalctl -k`; set it back to 0 afterwards.
- [ ] `update-initramfs` fails in the plymouth hook (`fonts.conf`, `fc-cache`): the `fontconfig`
      package is missing; the role installs it.
- [ ] Back to Debian's boot: `boot_grub_menu_hidden: false`, `boot_grub_quiet: false` and
      `boot_splash_enabled: false`, run the playbook, reboot. `boot_grub_quiet: false` also writes
      Debian's `quiet_boot="0"` back (`dpkg --verify grub-common` prints nothing for `10_linux`).
      The role removes its GRUB drop-in, clear-screen script, theme and Plymouth drop-in and puts
      Debian's `/etc/plymouth/plymouthd.conf` back (`dpkg --verify plymouth` prints nothing for it).

## 10. Ansible

```sh
cd ansible
ansible-playbook site.yml --ask-become-pass --check --diff     # what would change
ansible-playbook site.yml --ask-become-pass --tags kiosk       # one role
ansible -m ping moonlight_clients
```

- [ ] `moonlight_deb_sha256` set and matching the file in `artifacts/`.
- [ ] `firmware-intel-graphics` not installable: add `non-free-firmware` to the APT sources.
- [ ] Second run shows changes: see "Idempotency check" in `implementation-plan.md`.
