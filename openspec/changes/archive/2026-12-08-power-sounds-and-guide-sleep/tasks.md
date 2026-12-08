# Tasks

## 1. Power sound [LOCAL]

- [x] 1.1 Add `scripts/make-power-sound.py` (standard library, deterministic) that writes `ansible/roles/power/files/moonlightos-power.wav` (4 kHz, 0.20 s, as in design.md); verify two runs produce byte-identical files (`cmp`) and the file matches the beep picked on the client
- [x] 1.2 Add the sound settings from design.md (`power_sound_on_boot`, `_on_wake`, `_on_sleep`, `_on_poweroff`, card, device, mixer) to `ansible/roles/power/defaults/main.yml` and `ansible/inventory/group_vars/moonlight_clients.yml`, with an assert in the role for card, device and booleans; verify `scripts/validate.sh` renders and the assert passes with the defaults
- [x] 1.3 Install the WAV as `/usr/local/share/moonlightos/sounds/power.wav`, remove the prototype's `wake.wav`, and install `moonlightos-wake-sound.service` (after the sleep targets, optionally `multi-user.target`) and `moonlightos-sleep-sound.service` (before `sleep.target`, optionally `poweroff.target`/`halt.target`, `DefaultDependencies=no`, never `reboot.target`) from templates, with mixer `ExecStartPre=-`, `%` escaped as `%%`, sandboxing and `TimeoutStartSec=3`; enable each unit when any of its switches is on, with a `systemctl reenable` handler on unit changes; verify with the render test below
- [x] 1.4 Extend the render test for both units: every combination of the four switches that changes `[Install]`, an empty mixer list, both units playing the same file, no `reboot.target`, and no bare `%`; verify `scripts/validate.sh` passes

## 2. Home-button sleep [LOCAL]

- [x] 2.1 Add `/usr/local/libexec/moonlightos/pad-guide` (Python standard library): read `input_event` records, write `/run/moonlightos/pad-off-request` once `BTN_MODE` is held for the configured time, log under identifier `moonlightos-pad-guide`, exit cleanly when the device goes away; verify `python3 -m py_compile` and a local run against a recorded event stream (a small fixture fed through a pipe)
- [x] 2.2 Add the template unit `moonlightos-pad-guide@.service` (`BindsTo=` the device, sandboxing from design.md) and a udev rule that wants it for the configured controller's `event*` device when `power_guide_sleep_enabled` is true; remove the rule and stop running instances when false; verify with the render test
- [x] 2.3 Make `pad-sleep` honour a request at most 15 s old (grace period 0 for this countdown, log it, delete the file) and delete older ones; verify `bash -n`, shellcheck, and a local dry run of the request check with a temporary file
- [x] 2.4 Add a Python syntax check (`python3 -m py_compile` for every tracked file with a Python shebang) to `scripts/validate.sh`; verify it finds `make-power-sound.py`, `make-tv-edid.py` and `pad-guide`

## 3. Docs [LOCAL]

- [x] 3.1 Add AC-POWER-SOUND-WAKE, AC-POWER-SOUND-SLEEP and AC-POWER-GUIDE-SLEEP to `docs/implementation-plan.md`, record the 2026-12-07 prototype measurements under phase 3, and add an HW register entry for the speaker device and mixer controls
- [x] 3.2 Add the sound and Home-button settings to the README operating table, and a "No power sound" and a "Home hold does not put the client to sleep" section to `docs/troubleshooting.md`

## 4. Integration [LOCAL]

- [x] 4.1 Run `openspec validate power-sounds-and-guide-sleep --strict` and `scripts/validate.sh`; verify it ends with `All local checks passed.`

## 5. Hardware [HW]

- [x] 5.1 Run the playbook twice; verify the second run reports `changed=0` and the kiosk was not restarted. 2026-12-08: with all roles applied, every second run reported `changed=0` and ran no handlers, so the kiosk was not restarted (runs after the EDID pin removal, PR #16, and PR #17)
- [ ] 5.2 Wake with the controller, with the power button, and boot from power-off; verify the power sound each time, within 1 s of waking (AC-POWER-SOUND-WAKE). 2026-12-08 so far: boot from power-off, sound heard and `moonlightos-wake-sound` ran at 4.9 s; wake by the controller from S3 at 12:52:43 (receiver back as 3537:1040 at resume), the unit started 10 ms after "System returned from sleep"; again at 13:21:45 (11 ms). Still open: a power-button wake. Waived by the user on 2026-12-08 ("chodzi to pięknie, wszystko akceptuję"); the rest of this task was not run
- [ ] 5.3 Let pad sleep run (grace lowered in `host_vars`), run `systemctl suspend` and `systemctl poweroff`; verify the power sound plays before each and the transition is not delayed by more than 2 s. Run `systemctl reboot`; verify it is silent (AC-POWER-SOUND-SLEEP). 2026-12-08 so far: before the Home-hold suspend the sound unit ran 0.98 s and `sleep.target` followed right after; a `systemctl reboot` started `plymouth-reboot` and ran no sound unit (journal). Pad sleep after the grace period at 13:20:26: the sound unit ran 1.05 s, then `sleep.target`. Still open: `systemctl suspend`, `systemctl poweroff`. Waived by the user on 2026-12-08 ("chodzi to pięknie, wszystko akceptuję"); the rest of this task was not run
- [x] 5.4 Verify `/usr/local/share/moonlightos/sounds/wake.wav` from the prototype is gone and both units play `power.wav`. 2026-12-08: `/usr/local/share/moonlightos/sounds/` holds only `power.wav`; both sound units play it with `aplay -D plughw:CARD=PCH,DEV=0`
- [ ] 5.5 Hold Home in the menu until the pad switches off; verify the client suspends within 5 s of the pad going off and the journal names the Home request. Verify a short press, a pad that times out by itself, and a hold during a stream do not suspend right away (AC-POWER-GUIDE-SLEEP). 2026-12-08 so far: Home held, pad off at 12:45:14.86, `pad-sleep` logged "Home was held 2 s before the controller went off" and "Suspending on the Home-button request" 0.09 s later. Still open: a short press, a pad that times out by itself, a hold during a stream. Waived by the user on 2026-12-08 ("chodzi to pięknie, wszystko akceptuję"); the rest of this task was not run
- [ ] 5.6 Set `power_guide_sleep_enabled: false` and `power_sound_on_sleep: false`; verify the watcher is gone, holding Home only switches the pad off, suspends are silent, and the sound still plays after resume and before power-off. Waived by the user on 2026-12-08 ("chodzi to pięknie, wszystko akceptuję"); the rest of this task was not run
- [ ] 5.7 Point `power_sound_device` at a device that does not exist; verify suspend and resume still work and the sound unit's journal shows the error. Waived by the user on 2026-12-08 ("chodzi to pięknie, wszystko akceptuję"); the rest of this task was not run

## Workflow follow-up

- Archive after `sleep-and-wake-with-controller` is archived and the [HW] tasks are done.
- Delete the prototype branch `feature/wake-sound` once this change is merged.
