# Tasks

## 1. Spike: Plymouth after boot [HW]

Run by hand on the client, in maintenance-free normal operation with SSH. Record the results in
design.md before group 2 starts. If a step fails, stop and revise the design.

- [x] 1.1 With the kiosk stopped, start `plymouthd --mode=boot --attach-to-session` and `plymouth show-splash`; verify the logo shows on the TV. Then `plymouth deactivate`, start the kiosk and `plymouth quit --retain-splash` after `plymouth-handoff-wait`; verify Moonlight replaces the logo without a black gap or text (2026-12-09: logo shown with the kiosk stopped, then handed to the menu with no gap or text (owner))
- [x] 1.2 Show the splash, then `systemctl suspend`; wake with the pad. Verify the logo is the first picture after the wake (not the Moonlight menu) and that `plymouth --ping` still answers (2026-12-09: the logo was the first picture after the pad wake, and Plymouth was still running (owner, debugfs))
- [x] 1.3 Install a test theme with a refresh callback (moving dots) and a message callback. Verify that the animation runs at boot, after a resume and after `plymouth show-splash` started by hand, and that `plymouth display-message --text=...` draws the line (2026-12-09: the dots pulsed at boot, after a resume and after a manual show-splash; the message showed and hid; see design.md, spike results)

## 2. Boot role: theme and splash helper [LOCAL]

- [x] 2.1 Add the loader (three pulsing dots from `dot.png`, made by `scripts/make-loader-dot.py` and scaled like the logo) and the message and hide-message callbacks (global sprites) to `moonlightos.script`, as in the spike. Install `plymouth-label` and `fonts-dejavu-core` with the splash, and rebuild the initramfs when the theme changes, as for the logo. Verify with a local check that the script has balanced braces, uses only the calls the spike used, and that `dot.png` is a valid 64x64 RGBA PNG
- [x] 2.2 Add `moonlightos-splash` (`show`, `message`, `handoff`, `quit`) to the boot role, installed only with `boot_splash_enabled`. Verify with shellcheck and a stub test (`ansible/tests/test-moonlightos-splash.py`: the right plymouth calls, `plymouthd` started only when `--ping` fails)

## 3. Supervisor [LOCAL]

- [x] 3.1 Add `ansible/roles/kiosk/files/kiosk-console` as in design.md:
  - the states `loading`, `stream` and `menu`;
  - the host wait and Wake-on-LAN (from `kiosk-start-app`);
  - the message after `kiosk_start_host_wait_sec`;
  - the pad combo reader;
  - the outcome counting (two host ends within 120 s, two errors in a row → `menu`);
  - the maintenance and failed-unit checks.

  Verify with task 3.2
- [x] 3.2 Add `ansible/tests/test-kiosk-console.py` (stub `systemctl`, `moonlightos-splash`, a TCP listener as the host, UDP for Wake-on-LAN, a fake event device fed with `struct input_event` records) covering:
  - boot to `stream` when the host answers;
  - the message after the wait, then `stream` when the host answers late;
  - the combo in `loading` → `menu`;
  - outcomes `quit` (no restart by the supervisor), `host-ended` once → `stream` again, twice within 120 s → `menu`;
  - an `error` twice → `menu`;
  - `menu` restarted after an exit;
  - maintenance mode;
  - the kiosk unit refused at its start limit → no more starts; a crash (unit `failed`) → started again;
  - a kiosk left running when the supervisor starts in `menu` is stopped first (review on PR #36).
- [x] 3.3 Remove `kiosk-start-app`, its unit, test and marker handling. Move its Wake-on-LAN and wait tests into 3.2. Verify that `scripts/validate.sh` no longer references them

## 4. Kiosk session and units [LOCAL]

- [x] 4.1 `kiosk-session`: in console mode, read `/run/moonlightos/kiosk/mode`. For `stream`, run the app with the log copied to `$XDG_RUNTIME_DIR/stream.log`, then write the outcome; on `quit`, set the mode to `menu` and `exec` the menu. A missing mode file means the menu. Verify with `ansible/tests/test-kiosk-session.py`, using a stub `moonlight-qt` that prints the lines Moonlight 6.2.0 prints and exits as it does for: the quit combo, a graceful end, an error, a launch failure
- [x] 4.2 Templates:
  - `moonlightos-console.service` (`Restart=on-failure`, `WantedBy=multi-user.target`);
  - `moonlightos-console-resume.service` (`After=` and `WantedBy=` the sleep targets; restarts the supervisor);
  - `moonlightos-console-sleep.service` (`Before=sleep.target`, `DefaultDependencies=no`, `TimeoutStartSec=5`; stops the kiosk and runs `moonlightos-splash show`);
  - the kiosk unit's console variant (`Restart=no`, no `[Install]`, start limits and `OnFailure=` kept);
  - `MOONLIGHTOS_CONSOLE=1` in `moonlightos.conf`.

  Verify with render checks for a case with a start app (console units on, kiosk unit console variant) and one without (no console units, kiosk unit as today)
- [x] 4.3 `moonlightos-pair` and `moonlightos-maintenance`: stop the supervisor before stopping the kiosk; `pair` starts it again afterwards, `maintenance off` starts it. Verify with shellcheck and by reading both scripts against design.md decision 8

## 5. Power role [LOCAL]

- [x] 5.1 `pad-sleep` and `host-sleep`: with `MOONLIGHTOS_CONSOLE=1` in `moonlightos.conf`, stop the kiosk (`systemctl stop`) instead of `try-restart` before suspending. Verify with new cases in `test-pad-sleep.py` and `test-host-sleep.py`

## 6. Documentation and checks [LOCAL]

- [x] 6.1 Add AC-KIOSK-CONSOLE-BOOT, AC-KIOSK-CONSOLE-WAKE and AC-KIOSK-CONSOLE-MENU to `docs/implementation-plan.md`. Update the start app section of `README.md` (what shows when, how to open the menu) and add a `docs/troubleshooting.md` entry (`journalctl -b -t moonlightos-console`, mode and outcome files, how to get the menu by hand). Verify by reading them against the spec deltas
- [x] 6.2 Run `scripts/validate.sh`; verify it ends with `All local checks passed.`

## 7. On the client [HW]

- [x] 7.1 Run the playbook twice; verify the second run reports `changed=0`, `moonlightos-start-app.service` is gone, and the supervisor is active (2026-12-09: changed=19, then changed=0; moonlightos-start-app.service is gone and the supervisor is active)
- [x] 7.2 Cold boot with the PC asleep. Verify logo with the loader, then Big Picture, and never the Moonlight menu; record the time from power-on (AC-KIOSK-CONSOLE-BOOT) (2026-12-09: owner confirmed logo, logo on black, Big Picture, no menu. From the kernel's start: supervisor at 7.0 s, the PC woke by WoL and answered at 25.7 s (18.0 s), the stream started at 28.7 s; firmware time not included)
- [x] 7.3 Put everything to sleep (Home hold), wake with the pad. Verify the loading screen is the first picture, then Big Picture, no menu; record the time (AC-KIOSK-CONSOLE-WAKE) (2026-12-09: Home hold put the client, the TV (after homelab #268 fixed the input name) and the PC to sleep; the pad wake showed the loading screen, the host answered after 17.6 s and Big Picture streamed. No menu; Moonlight's own window and "Starting..." screen showed for about 2 s, as the proposal accepts (a follow-up change patches them))
- [x] 7.4 In a stream press Start+Select+LB+RB: the menu opens and stays. On the loading screen (PC unplugged) press it: the menu opens. With the PC unplugged, wait 90 s: the message shows (AC-KIOSK-CONSOLE-MENU) (2026-12-09: owner confirmed all three. The PC was cut off with a temporary nftables drop rule on the client instead of unplugging it; log: "did not answer within 90 s; showing the message", then "Menu combo pressed on the loading screen.")
- [x] 7.5 "Exit Big Picture" on the PC once: back to the loading screen, then Big Picture again. Twice within 2 minutes: the menu (2026-12-09: waived by the owner. On this host, leaving Big Picture shows the desktop and the stream goes on, so the host never ends the stream this way. The host-ended path is covered by `test-kiosk-console.py`)
- [x] 7.6 Set a wrong app name: Moonlight's error, then one retry, then the menu, and no loop (2026-12-09: `MOONLIGHTOS_START_APP` set to a wrong name by hand and restored afterwards; owner confirmed the error dialog on black, one retry, then the menu; log: "trying once more", "failed twice in a row; opening the menu")
- [x] 7.7 Every sleep path (pad off 15 min, Home hold in a stream, host-away sleep, `systemctl suspend`) ends on the loading screen and wakes to it (2026-12-09: all four confirmed by the owner; each pad wake showed the loading screen first, then Big Picture. Seen on the way: after the host-away sleep the pad stays connected, and switching it off wakes the client (the USB receiver changes its ID, as when the pad is switched on); the owner accepted this, the pad switches itself off later)
- [x] 7.8 `moonlightos-pair` and maintenance mode on and off work as before (2026-12-09: maintenance on showed the login prompt with a blinking cursor, off brought the console back; `moonlightos-pair` against the paired host showed Moonlight's pairing dialog on the TV and, after its timeout, the console streamed again)

## Workflow follow-up

- Archive after the [HW] groups pass.
