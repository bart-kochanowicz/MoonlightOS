# Tasks

## 1. Kiosk session [LOCAL]

- [x] 1.1 Add the settings from design.md (`kiosk_start_host`, `kiosk_start_app`, `kiosk_start_host_mac`, `kiosk_start_on_boot`, `kiosk_start_on_wake`, `kiosk_start_host_wait_sec`) to `ansible/roles/kiosk/defaults/main.yml`. Add the app name and the switches (not the host or the MAC) to `ansible/inventory/group_vars/moonlight_clients.yml`. Add asserts for them. Verify the render test passes with the defaults and fails for a bad MAC and for a host with a space
- [x] 1.2 Write `MOONLIGHTOS_START_HOST` and `MOONLIGHTOS_START_APP` to `kiosk.env` (empty when off), and add a `tmpfiles.d` entry for `/run/moonlightos/kiosk` (kiosk user, 0755). Verify with the render test
- [x] 1.3 Change `kiosk-session`: with arguments, pass them through as today. Without arguments, a marker and a host set: delete the marker, run `stream` without `exec`, then `exec` the menu. Under `cage`, run both steps inside one compositor. Log which path ran. Verify `bash -n`, shellcheck, and a local dry run (`ansible/tests/test-kiosk-session.py`) with a stub `moonlight-qt` and `cage` on variables that override `/usr/bin/moonlight-qt` and `/usr/bin/cage` for: no marker, marker, marker with an empty host, a stale marker, arguments (`pair`), and both session types

## 2. Start helper and unit [LOCAL]

- [x] 2.1 Add `ansible/roles/kiosk/files/kiosk-start-app` (Python standard library) as in design.md:
  - guards (kiosk active, no maintenance file, no stream, using the same journal check as `pad-sleep`);
  - waiting for TCP 47989 on the host on the monotonic clock (this also covers the link);
  - a magic packet to the host's address on UDP 9 and 47998 every 5 s when a MAC is set;
  - the guards again, then the marker and `systemctl try-restart`;
  - log lines under `moonlightos-start-app`.

  Verify `py_compile`, and a local test (`ansible/tests/test-kiosk-start-app.py`, `unittest`) against a TCP listener on 127.0.0.1 and a UDP listener with the guards stubbed: the host answers at once, the host answers after a few seconds (packets seen meanwhile), the host never answers (exits after the wait, no marker), a stream appears during the wait (no marker), and a MAC with `:` and with `-`. Call the test from `scripts/validate.sh`
- [x] 2.2 Add the template `moonlightos-start-app.service`: `Type=exec`, `After=moonlight-kiosk.service`, `[Install]` for `multi-user.target` and/or the four sleep targets per switch, `RuntimeMaxSec` = wait + 60, `SyslogIdentifier=moonlightos-start-app`. Install and enable it when the host and app are set, and disable and remove it otherwise, with a `reenable` handler when `[Install]` changes. Verify with the render test: each switch combination, none, and `After=` the sleep targets for wake

- [x] 2.3 After the first guard check, restart the kiosk to the menu when its Moonlight is a `moonlight-qt stream` process with no stream running (the error dialog after a lost connection), then wait for the host as before. Verify with the local test: stale dialog and host never answers (one restart, menu), stale dialog and host answers (two restarts, marker), the menu process and a running start app stream left alone

## 3. Docs [LOCAL]

- [x] 3.1 Add AC-KIOSK-START-APP and AC-KIOSK-START-APP-WAKE to `docs/implementation-plan.md` (phase 3), with HW register entries for "`moonlight-qt stream` draws and streams under EGLFS on this client" and "time from host wake to TCP 47989 answering". Add the settings to the README operating table, with the `host_vars` example using placeholders (`192.0.2.10`, `02:00:00:00:00:00`). Add a "The start app does not start" section to `docs/troubleshooting.md` (`journalctl -t moonlightos-start-app`, `moonlight-qt list <host>` for app names, ARP offload on the host). Verify with markdownlint and the address check

## 4. Integration [LOCAL]

- [x] 4.1 Run `openspec validate start-app-on-wake --strict` and `scripts/validate.sh`; verify it ends with `All local checks passed.`

## 5. Hardware [HW]

- [x] 5.1 Run the playbook twice with the host and MAC in `host_vars`; verify the second run reports `changed=0` and the kiosk was not restarted by the second run
  - 2026-12-08, host (`kiosk_sunshine_host`) and MAC in `host_vars`: the run after the stale start app fix changed only the helper; the next run reported `changed=0`, and the kiosk stayed active since 22:09:40 through both runs
- [ ] 5.2 Cold boot with the host awake; verify logo, then menu, then Big Picture streams with sound and controller, and record the time from power-on (AC-KIOSK-START-APP)
- [x] 5.3 Put the client and the host to sleep for at least 30 minutes, then switch the pad on. Verify the menu comes back, the host wakes from the client's packet, and Big Picture streams once the host answers. Record the times: pad on → menu → host answering → stream (AC-KIOSK-START-APP-WAKE)
  - 2026-12-08, pad wake with the host awake (deployed together with `notify-home-assistant-on-power` on a local test branch): resume 21:01:24.1, host answered 9.0 s later (link up), kiosk restarted at +9.6 s, `Starting video stream` at +13.5 s; Big Picture on the TV with sound and controller (user). The host woken by the client after 35 min and after 1 min of sleep did not wake: 32 packets sent, no answer. Cause: the host's Realtek RTL8125 does not answer ARP in S3 (Mac on the host's subnet: `(incomplete)` after `arp -d`), with ARP offload on, drivers 10.68 (2023) and 10.80 (2026), and power saving off. The gateway drops the routed packets. Not ticked
  - 2026-12-08, with a permanent ARP entry for the host on the gateway (homelab `ucg-runtime`): host asleep 44 min (since 21:25), client asleep, pad on at 22:09:21 → TV packet about +9 s, host answered on TCP 47989 at +19.0 s (6 packets), `Starting video stream` at +22 s; TV, menu and Big Picture as expected (user). Passed
  - Seen on the way: the host went to sleep during the previous start app stream (21:25); Moonlight's `stream` showed "Connection terminated" and waited for the dialog to be closed, so the menu did not come back, and that dialog was on screen after the next wake until the kiosk restart
- [ ] 5.4 End the stream with Start+Select+LB+RB and, separately, by closing Big Picture on the host; verify the menu appears and the app is not started again. Kill `moonlight-qt` during the start app's stream; verify the menu comes back, not the app
  - Partly seen on 2026-12-09: quitting with Start+Select+LB+RB and closing Big Picture brought the menu back without starting the app again (owner, also in sleep-when-host-sleeps 4.4). Killing `moonlight-qt` was not tried
  - 2026-12-08: Start+Select+LB+RB at 21:03:12 → `stream ended (exit 0); showing the menu` at 21:03:13, no second start. Closing Big Picture on the host and the kill test still to do
- [ ] 5.5 With the host off, wake the client; verify the menu stays after the wait and the journal says so. During a wait, start a stream by hand from the menu; verify it is not cut off
- [ ] 5.6 Turn on maintenance mode and resume; verify no start. Run `moonlightos-pair`; verify pairing works and no start happens meanwhile
- [ ] 5.7 Set a wrong app name; verify Moonlight's error, then the menu, and no loop
- [ ] 5.8 Put the host to sleep during the start app's stream, then put the client to sleep. Wake the client; verify the menu replaces the "Connection terminated" dialog within a few seconds of the wake, before the host answers

## Workflow follow-up

- Independent of `notify-home-assistant-on-power`, which may be merged before or after this change.
  With both, the host gets packets from the client and from Home Assistant, which is harmless.
- Archived on 2026-12-09 at the owner's request, after daily use. 5.4 was only partly seen (killing
  `moonlight-qt` was not tried). Not run on hardware: 5.2 (cold boot
  timing), 5.5 (host off at wake, manual stream during the wait), 5.6 (maintenance mode and pairing)
  and 5.7 (wrong app name). `ansible/tests/test-kiosk-start-app.py` and `test-kiosk-session.py`
  cover these paths locally. 5.8 is superseded: since `sleep-when-host-sleeps` the client restarts
  the kiosk to the menu before it suspends when the host went away, so no dialog is left.
- Archive after the [HW] tasks are done.
