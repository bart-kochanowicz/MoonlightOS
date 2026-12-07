# Tasks

## 1. Sounds [LOCAL]

- [ ] 1.1 Add `scripts/make-power-sounds.py` (standard library, deterministic) that writes `ansible/roles/power/files/moonlightos-wake.wav` (4 kHz, 0.20 s, as in design.md) and `moonlightos-sleep.wav` (two short beeps); verify two runs produce byte-identical files (`cmp`)
- [ ] 1.2 Add the sound settings from design.md to `ansible/roles/power/defaults/main.yml` and `ansible/inventory/group_vars/moonlight_clients.yml`, with an assert in the role for card, device and booleans; verify `scripts/validate.sh` renders and the assert passes with the defaults
- [ ] 1.3 Install the WAV files to `/usr/local/share/moonlightos/sounds/` and the units `moonlightos-wake-sound.service` and `moonlightos-sleep-sound.service` from templates (targets, ordering, mixer `ExecStartPre=-`, `%` escaped as `%%`, sandboxing, `TimeoutStartSec=3`); enable or disable each from its switch, with a `systemctl reenable` handler on unit changes; verify with the render test below
- [ ] 1.4 Extend the render test for both units: `On boot` true and false, an empty mixer list, and no bare `%` in the rendered files; verify `scripts/validate.sh` passes

## 2. Home-button sleep [LOCAL]

- [ ] 2.1 Add `/usr/local/libexec/moonlightos/pad-guide` (Python standard library): read `input_event` records, write `/run/moonlightos/pad-off-request` once `BTN_MODE` is held for the configured time, log under identifier `moonlightos-pad-guide`, exit cleanly when the device goes away; verify `python3 -m py_compile` and a local run against a recorded event stream (a small fixture fed through a pipe)
- [ ] 2.2 Add the template unit `moonlightos-pad-guide@.service` (`BindsTo=` the device, sandboxing from design.md) and a udev rule that wants it for the configured controller's `event*` device when `power_guide_sleep_enabled` is true; remove the rule and stop running instances when false; verify with the render test
- [ ] 2.3 Make `pad-sleep` honour a request at most 15 s old (grace period 0 for this countdown, log it, delete the file) and delete older ones; verify `bash -n`, shellcheck, and a local dry run of the request check with a temporary file
- [ ] 2.4 Add a Python syntax check (`python3 -m py_compile` for every tracked file with a Python shebang) to `scripts/validate.sh`; verify it finds `make-power-sounds.py`, `make-tv-edid.py` and `pad-guide`

## 3. Docs [LOCAL]

- [ ] 3.1 Add AC-POWER-SOUND-WAKE, AC-POWER-SOUND-SLEEP and AC-POWER-GUIDE-SLEEP to `docs/implementation-plan.md`, record the 2026-12-07 prototype measurements under phase 3, and add an HW register entry for the speaker device and mixer controls
- [ ] 3.2 Add the sound and Home-button settings to the README operating table, and a "No wake or sleep sound" and a "Home hold does not put the client to sleep" section to `docs/troubleshooting.md`

## 4. Integration [LOCAL]

- [ ] 4.1 Run `openspec validate power-sounds-and-guide-sleep --strict` and `scripts/validate.sh`; verify it ends with `All local checks passed.`

## 5. Hardware [HW]

- [ ] 5.1 Run the playbook twice; verify the second run reports `changed=0` and the kiosk was not restarted
- [ ] 5.2 Tune the sleep sound by ear on the client (length and gap of the two beeps); regenerate and commit
- [ ] 5.3 Wake with the controller, with the power button, and boot from power-off; verify the wake sound each time, within 1 s of waking (AC-POWER-SOUND-WAKE)
- [ ] 5.4 Let pad sleep run (grace lowered in `host_vars`) and run `systemctl suspend`; verify the sleep sound plays before each suspend and the suspend is not delayed by more than 2 s (AC-POWER-SOUND-SLEEP)
- [ ] 5.5 Hold Home in the menu until the pad switches off; verify the client suspends within 5 s of the pad going off and the journal names the Home request. Verify a short press, a pad that times out by itself, and a hold during a stream do not suspend right away (AC-POWER-GUIDE-SLEEP)
- [ ] 5.6 Set `power_guide_sleep_enabled: false` and `power_sleep_sound_enabled: false`; verify the watcher is gone, holding Home only switches the pad off, and suspends are silent while the wake sound still plays
- [ ] 5.7 Point `power_sound_device` at a device that does not exist; verify suspend and resume still work and the sound unit's journal shows the error

## Workflow follow-up

- Archive after `sleep-and-wake-with-controller` is archived and the [HW] tasks are done.
- Delete the prototype branch `feature/wake-sound` once this change is merged.
