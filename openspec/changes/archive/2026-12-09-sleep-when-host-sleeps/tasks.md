# Tasks

## 1. Helper [LOCAL]

- [x] 1.1 Add `ansible/roles/power/files/host-sleep` (Python standard library) as in design.md:
  - follow the kiosk log with `journalctl -f`;
  - start a probe on `Connection terminated: <non-zero>`, cancel it on `Starting video stream`;
  - probe TCP 47989 every 2 s against `--wait-sec`;
  - when the wait runs out, check maintenance and SSH, log what blocks (a new stream already ended the wait);
  - otherwise `try-restart` the kiosk, then `systemctl suspend`;
  - restart `journalctl` if it exits.

  Verify with task 1.2
- [x] 1.2 Add `ansible/tests/test-host-sleep.py` (unittest; stub `journalctl` that prints scripted lines, stub `systemctl` and `loginctl`; 192.0.2.1 as a gone host, 127.0.0.1 as an up host) covering:
  - lost stream and host gone: restart, then suspend, after about the wait;
  - graceful termination (code 0): nothing;
  - host that answers, or refuses the port, before the wait ends: nothing, and "answers again" logged;
  - a stream that ends without a termination line (quit from the controller), and no host set: nothing;
  - new stream during the wait: nothing;
  - maintenance file, and SSH session: no restart and no suspend, reason logged;
  - two lost streams in a row: one suspend each.

  Verify that `scripts/validate.sh` runs it and it passes

## 2. Role [LOCAL]

- [x] 2.1 Add `power_host_sleep_enabled` (true) and `power_host_sleep_wait_sec` (30) to `ansible/roles/power/defaults/main.yml` and `ansible/inventory/group_vars/moonlight_clients.yml`. Assert in `tasks/validate.yml` that the wait is an integer from 10 to 600. Verify that `ansible/tests/power-bad-setting.yml` gets a failing case for 5 and for "abc"
- [x] 2.2 Install the helper to `/usr/local/libexec/moonlightos/host-sleep`. Add `moonlightos-host-sleep.service.j2`: `Type=simple`, `Restart=on-failure`, `After=moonlight-kiosk.service`, `SyslogIdentifier=moonlightos-host-sleep`, `WantedBy=multi-user.target`, ExecStart with `--wait-sec`. Add it to `power_optional_units`, wanted when enabled and `kiosk_sunshine_host` is set. Verify with render checks in `ansible/tests/render-case.yml`: the unit's lines, wanted with a host, not wanted without one, and not wanted when disabled

## 3. Documentation [LOCAL]

- [x] 3.1 Add AC-POWER-HOST-SLEEP to `docs/implementation-plan.md` (phase 3), the behaviour to `README.md` (operating table: how the client follows the PC to sleep, how to turn it off) and a `docs/troubleshooting.md` entry (`journalctl -b -t moonlightos-host-sleep`, what each log line means). Note under AC-KIOSK-NETLOSS that a pull longer than `power_host_sleep_wait_sec` suspends the client. Verify by reading them against the spec delta
- [x] 3.2 Run `scripts/validate.sh`; verify it ends with `All local checks passed.`

## 4. On the client [HW]

- [x] 4.1 Run the playbook twice; verify the second run reports `changed=0` and `moonlightos-host-sleep.service` is active (2026-12-09: changed=4, then changed=0; the watcher is active and enabled)
- [x] 4.2 During a Big Picture stream choose "Sleep" in Big Picture. Verify that about 30 s after "Connection terminated" the menu shows, the power sound plays and the client suspends. Verify that the TV goes off (Home Assistant trace) and that the journal says the host stopped answering. Record when the pad switches itself off (AC-POWER-HOST-SLEEP) (2026-12-09: "Sleep" in Big Picture put the client and the TV to sleep. The GameSir pad stayed on; its receiver has no power-off command, and unplugging it only drops the link (owner). Journal not read: the client was asleep)
- [x] 4.3 Wake with the pad after 4.2. Verify that the TV, the PC and Big Picture come back as after any wake (2026-12-09: passed in the owner's repeated tests)
- [x] 4.4 Quit a stream with Start+Select+LB+RB, and separately close Big Picture on the host. Verify that the client stays awake and the journal shows no probe, or a graceful end (2026-12-09: passed in the owner's repeated tests)
- [x] 4.5 Pull the client's network cable for about 15 s during a stream. Verify that the client stays awake ("host is back" in the journal) and a new stream can be started (2026-12-09: passed in the owner's repeated tests)

## Workflow follow-up

- Archive the change after the [HW] group passes.
