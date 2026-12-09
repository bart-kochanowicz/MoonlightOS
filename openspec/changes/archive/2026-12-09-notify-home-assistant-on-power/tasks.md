# Tasks

## 1. Helper [LOCAL]

- [x] 1.1 Add `ansible/roles/power/files/power-notify` (Python standard library) with the commands `wake`, `sleep` and `tv`, as described in design.md: URL from `$CREDENTIALS_DIRECTORY/url`, POST of `{"event": ...}` with a verifying TLS context, the wake retry loop (`--retry-sec`), a single attempt with a 2 s timeout for sleep, waiting for a carrier and a default route, the magic packet sent three times to the limited broadcast address (`<broadcast>`), UDP port 9, log lines that show the host but never the path, and exit code 0 when nothing is configured. Verify `python3 -m py_compile` through `scripts/validate.sh`
- [x] 1.2 Add a local test (`ansible/tests/test-power-notify.py`, `unittest`) that runs the helper against a local `http.server` on 127.0.0.1 and a UDP listener: body and headers of wake and sleep, a 500 followed by a 200 (one retry, then stop), a server that never answers (sleep returns within 3 s), and the 102-byte packet for a MAC with `:` and with `-` separators. The test points the helper at a test interface/route so the link wait passes. Call it from `scripts/validate.sh`. Verify the test fails when the helper is broken, for example with the wrong packet length

## 2. Role [LOCAL]

- [x] 2.1 Add `power_events_url`, `power_events_on_wake`, `power_events_on_sleep`, `power_events_retry_sec` and `power_events_tv_mac` to `ansible/roles/power/defaults/main.yml`, and the switches (not the URL or the MAC) to `ansible/inventory/group_vars/moonlight_clients.yml`. Add asserts to `tasks/validate.yml` (URL scheme, MAC format, booleans, window ≥ 5). Verify the render test passes with the defaults and fails for a bad URL and a bad MAC
- [x] 2.2 Install the helper. Write `/etc/moonlightos/power-events.url` (root, 0600) with `no_log: true` and `diff: false` when the URL is set, and remove it when the URL is empty. Verify with `ansible-playbook --check --diff` on the render play that no URL appears in the output
- [x] 2.3 Add templates for `moonlightos-power-events-resume.service`, `moonlightos-power-events-suspend.service` and `moonlightos-power-events.service` (ordering, `LoadCredential=`, `DynamicUser=yes`, `SyslogIdentifier=moonlightos-power-events`, sandboxing with `RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6`, timeouts, no `Conflicts=` between suspend and resume (see design.md), reboot check in `ExecStop=`). Generalise `tasks/sound-unit.yml` into an include that installs and enables, or disables and removes, any optional power unit, and use it for the sound units and the three new ones. Verify the sound units render byte-identical to before
- [x] 2.4 Extend `ansible/tests/render-case.yml`. With the URL and MAC empty, no event units are installed. With only the MAC set, only `tv` is called. With the URL and sleep off, there is no suspend unit. In every case, no rendered unit contains the URL, the power-off unit is `After=network-online.target`, and the suspend unit has `TimeoutStartSec=3`. Verify with `scripts/validate.sh`

## 3. Docs [LOCAL]

- [x] 3.1 Add `docs/home-assistant.md` with:
  - the contract (method, URL form, body, timing, no event on reboot);
  - the `host_vars` example with placeholders (`https://ha.example.com/api/webhook/<id>`, `02:00:00:00:00:00`);
  - an example Home Assistant automation with placeholders: webhook trigger with `local_only`, TV on, then `media_player.select_source`, Wake-on-LAN of the host, TV off on sleep only on the client's input;
  - the prerequisites (TV "Turn on via Wi-Fi/LAN", wired or Wi-Fi MAC, HTTPS reachable from the client's network).

  Verify with markdownlint and the address check in `scripts/validate.sh`
- [x] 3.2 Add AC-POWER-NOTIFY, AC-POWER-TV-WAKE and AC-POWER-CHAIN to `docs/implementation-plan.md` (phase 3, items 3 and 4), with HW register entries for "the TV wakes from a magic packet sent by the client" and "time from resume to the first accepted wake event". Add the settings to the README operating table and a "TV or host does not wake with the client" section to `docs/troubleshooting.md` (`journalctl -t moonlightos-power-events`). Verify with markdownlint

## 4. Integration [LOCAL]

- [x] 4.1 Run `openspec validate notify-home-assistant-on-power --strict` and `scripts/validate.sh`; verify it ends with `All local checks passed.`

## 5. Hardware: client side [HW]

- [ ] 5.1 Run the playbook twice with the URL and the MAC set in `host_vars`; verify the second run reports `changed=0`, the kiosk was not restarted, `/etc/moonlightos/power-events.url` is root 0600, and neither the playbook output nor `systemctl show` of the three units contains the URL
  - Partly seen on 2026-12-09: with the URL and the MAC in host_vars, every second run reported changed=0 and left the kiosk alone; the local check keeps the URL out of the playbook output. The file mode and `systemctl show` were not rechecked on the client
- [ ] 5.2 Point the URL at a test receiver on the LAN (for example `python3 -m http.server`-style logger, or a Home Assistant webhook that only logs). Verify one wake after a pad wake, a power-button wake and a cold boot, and record the time from wake to the accepted request (AC-POWER-NOTIFY)
  - Partly seen on 2026-12-09, against the Home Assistant webhook: a wake event after each pad wake, in the HA traces; the resume unit took about 22 s including the link wait and the TV packets. A power-button wake and the exact time were not recorded
- [ ] 5.3 Verify one sleep before pad sleep, before a Home-hold sleep, before `systemctl suspend` and before `systemctl poweroff`, and nothing on `systemctl reboot` (AC-POWER-NOTIFY)
  - Partly seen on 2026-12-09, in the HA traces: a sleep event before pad sleep and before each Home-hold sleep. `systemctl suspend`, `poweroff` and `reboot` were not tried separately
- [ ] 5.4 Stop the receiver, and separately unplug the network cable. Verify suspend is delayed by no more than 3 s, resume and the kiosk are unaffected, and the journal shows the failures without the URL path
- [ ] 5.5 With the TV in standby and "Turn on via Wi-Fi/LAN" on, wake the client with the controller; verify the TV switches on within 10 s of the wake, and record the time (AC-POWER-TV-WAKE)
  - Partly seen on 2026-12-09: the TV switched on from standby on every pad wake (owner); the time was not measured
  - 2026-12-08, TV MAC only (no URL): the TV switched on from standby after a cold boot and after a pad wake (user saw it 3 times); the second playbook run reported `changed=0`. Journal: resume 20:05:27.07, carrier +3.5 s, first packet about +8.6 s (dhcpcd drops the address on carrier loss and the helper waits for the default route). TV switch-on time not measured yet, so not ticked

## 6. Hardware: end to end [HW]

- [ ] 6.1 With the Home Assistant automation in place, switch the pad on with the client asleep, the TV in standby on another input, and the host asleep. Verify the Moonlight menu shows on the TV with the host online, and record the time (AC-POWER-CHAIN)
  - Partly seen on 2026-12-09: pad on with everything asleep; the TV came on and HA switched it to HDMI 3, the PC woke and the start app streamed Big Picture (owner, HA trace). Time not recorded
- [ ] 6.2 Hold Home to put the client to sleep; verify the TV switches off only when it was on the client's input
  - Partly seen on 2026-12-09: a Home hold turned the TV off with `moonlight_console_tv_off_on_sleep` on (owner); the case of the TV on another input was not tried
- [ ] 6.3 Verify the reboot check: `systemctl reboot` sends no sleep event, and the wake after the boot is sent

## Workflow follow-up

- The Home Assistant side is prepared in the homelab repository (a separate PR). Merge order does not
  matter, because the client sends nothing until `power_events_url` is set.
- Archived on 2026-12-09 at the owner's request, after daily use. The tasks left open above were only
  partly seen on hardware (the notes say what is missing: timings, power-button wake, `systemctl
  suspend`/`poweroff`, the TV on another input, file mode checks). Not run at all: 5.4 (receiver
  down, cable unplugged: suspend delay and logs) and 6.3 (no sleep event on reboot).
  The local tests in `ansible/tests/test-power-notify.py` cover both paths.
- Archive after the [HW] tasks are done.
