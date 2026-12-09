# Tasks

## 1. Pad sleep helper [LOCAL]

- [x] 1.1 Add environment overrides to `ansible/roles/power/files/pad-sleep` for the two config files, the request file, the USB device directory and the maintenance file, keeping today's paths as defaults. Verify `bash -n` and shellcheck pass, and that the unit template sets none of them
- [x] 1.2 For a fresh Home request: check maintenance mode and SSH first. If neither blocks and a stream is running, log that the stream is ended for a Home-button request, run `systemctl try-restart` on the kiosk unit, wait up to 20 s for no stream, then suspend. If a stream is still running after 20 s, log it and fall back to the normal countdown. Requests without a stream and the grace countdown stay as they are. Verify with task 1.3
- [x] 1.3 Add `ansible/tests/test-pad-sleep.py` (unittest, stub `systemctl`, `pgrep`, `journalctl`, `loginctl`, a fake USB tree, POLL of 1 s) covering:
  - request in the menu: suspends without restarting the kiosk;
  - request during a stream: restarts the kiosk, then suspends;
  - request during a stream that does not end: no suspend, and the log says so;
  - request with the maintenance file, and with a remote session: no restart, no suspend;
  - no request during a stream: no restart, no suspend while the stream runs;
  - stale request (older than 15 s): normal grace;
  - pad back during the countdown: exits without a suspend.

  Verify that `scripts/validate.sh` runs it and it passes

## 2. Documentation [LOCAL]

- [x] 2.1 Update AC-POWER-GUIDE-SLEEP in `docs/implementation-plan.md` (a hold during a stream ends the stream and suspends within 10 s), and the gesture's description in `README.md` and `docs/troubleshooting.md` (what the journal says, and that a pad timing out during a stream still keeps the client awake). Verify by reading the three places against the spec delta
- [x] 2.2 Run `scripts/validate.sh` and verify it ends with `All local checks passed.`

## 3. On the client [HW]

- [x] 3.1 Run the playbook twice; verify the second run reports `changed=0`
- [x] 3.2 During a start-app (Big Picture) stream, hold Home until the pad switches off. Verify that the menu shows, the power sound plays, and the client suspends within 10 s of the pad going off. Verify that `journalctl -b -t moonlightos-pad-sleep` names the Home request and the ended stream (AC-POWER-GUIDE-SLEEP) (2026-12-09: three holds at 12:20:55, 12:21:43 and 12:46:26; each time "Ending the stream for the Home-button request", the menu back within 1-2 s, then "Suspending on the Home-button request")
- [x] 3.3 Wake with the pad after 3.2. Verify that the start app streams without a "Connection terminated" dialog, and that Big Picture continues where it was if the PC did not sleep (2026-12-09, owner)
- [x] 3.4 Repeat 3.2 with a stream started from the menu, and verify that the menu is back after the resume (2026-12-09, owner)
- [x] 3.5 During a stream, let the pad switch off without a Home hold (or take its battery out). Verify the client stays awake and the stream continues (2026-12-09: owner, and the journal at 12:05:18 says "Not counting: a stream is running"). The SSH half of this check was skipped by the owner's decision on 2026-12-09; see the follow-up below
- [x] 3.6 Press Home briefly during a stream. Verify Big Picture opens its guide as before and nothing is requested (2026-12-09, owner)
- [x] 3.7 With the homelab PC sleep option on, after 3.2 and without touching the PC, verify the Home Assistant trace shows the PC as `idle` and the PC sleeps about 2 minutes later (2026-12-09: trace at 12:21:44 CET, pc_state idle after the 2 min wait, sleep button pressed, PC slept; a wake 28 s after an earlier sleep cancelled that run as designed)

## Workflow follow-up

- Not checked on hardware: a Home hold during a stream with an SSH session open (the client should stay awake and the stream continue). The owner skipped it on 2026-12-09; the SSH guard code is unchanged and `test_request_with_an_ssh_session` covers it locally.
- Archive the change after the [HW] group passes.
