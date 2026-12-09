# Design

## Context

`pad-guide` (one instance per controller input device) watches the Home button without grabbing the
device, so Moonlight and the host still get every press. After a hold of `power_guide_hold_sec` it
writes a timestamp to `/run/moonlightos/pad-off-request`. When the receiver reports the pad gone,
udev restarts `moonlightos-pad-sleep.service` (root). `pad-sleep` takes the request (fresh means at
most 15 s old) and counts down from 0 instead of `GRACE`. While a blocker holds (maintenance file, a
running stream, an SSH session) it does not count. The stream test is the journal check also used by
`kiosk-start-app`: the last of "Starting video stream" and "Global video stats" from the kiosk user's
`moonlight-qt`.

`kiosk-start-app` already deals with a start-app stream that died with the client asleep: it restarts
the kiosk to the menu after the resume, before it streams again. A stream started from the menu has no
such handling; Moonlight shows its error dialog over the menu.

## Goals / Non-Goals

**Goals:**
- A Home request suspends the client during a stream, with the stream ended before the suspend.
- Requests without a stream, the grace countdown and every guard other than the stream behave as now.
- `pad-sleep` gets a local test, as the Python helpers have.

**Non-Goals:**
- Quitting the app on the host, or telling Sunshine anything.
- Ending a stream when the pad goes off without a Home hold.

## Decisions

**End the stream with `systemctl try-restart moonlight-kiosk.service`, then suspend.** For a fresh
Home request only, `pad-sleep` checks the guards other than the stream first. If none holds and a
stream is running, it logs "Ending the stream for the Home-button request", restarts the kiosk, waits
until no stream is running (at most `TimeoutStopSec` of the kiosk, 10 s, plus a few seconds for the
start), then suspends. The restart stops Moonlight with SIGTERM. Moonlight closes the stream, Sunshine
sees the client leave and keeps the app (Big Picture) running on the host, and the kiosk comes back
with the menu and no start marker. After the resume, `kiosk-start-app` writes a new marker and the
start app streams as after any resume.
- Rejected: suspend with the stream open and let the resume clean up. This works for the start app,
  which `kiosk-start-app` already restarts out of its error dialog, but a stream started from the menu
  would come back as Moonlight's "Connection terminated" dialog. Sunshine would also hold a dead
  session until its own timeout.
- Rejected: `moonlight-qt quit <host>` before the suspend. It closes Big Picture and the game on the
  host and loses unsaved progress. Putting the PC to sleep is Home Assistant's job, after its own
  checks.
- Rejected: stop the kiosk instead of restarting it. The client would resume to a blank screen until
  something starts the kiosk; `try-restart` keeps "kiosk running" true, which the resume path checks.

**The stream stays a blocker for the grace countdown.** A pad that dies or times out during a long
cutscene must not end the stream. Only the explicit gesture, a hold of at least 3 s followed by the pad
switching off within 15 s, ends one.

**If the stream does not end, do not suspend.** If a stream is still running 20 s after the restart
(the restart failed, or a new stream started at once), `pad-sleep` logs it and falls back to the normal
countdown, in which the stream blocks. It never suspends under a live stream.

**Test hooks.** `pad-sleep` reads its paths from environment variables with the current paths as
defaults: the two config files, the request file, the USB device directory and the maintenance file.
Commands come from `PATH`. `ansible/tests/test-pad-sleep.py` runs it with stub `systemctl`, `pgrep`,
`journalctl` and `loginctl` and a fake USB tree, as `test-kiosk-start-app.py` does. The unit sets none
of the variables, so production behaviour is unchanged.

## Risks / Trade-offs

- [A Home hold during a game also reaches the host as the guide button] → Steam opens its overlay for
  a moment. The stream ends right after, and the PC goes to sleep or keeps the overlay for the next
  session. Same as today.
- [Kiosk restart takes longer than the bound] → no suspend, logged. The operator can hold Home again,
  or the grace countdown applies once the stream is gone.
- [The client sleeps in the middle of a game the operator did not mean to leave] → needs a 3 s hold
  until the pad switches off, the same gesture as in the menu. Big Picture and the game keep running
  on the host until Home Assistant puts the PC to sleep (only when nobody used it after the client
  slept).
- [Home Assistant sees input from the hold itself] → the hold ends when the pad switches off, a few
  seconds before the sleep event, inside the 15 s grace of the homelab PC-sleep check.

## Migration Plan

Roll out with the playbook. It replaces `pad-sleep`, and udev starts the new copy at the next "pad
gone" event. Rollback: revert the change and run the playbook again.
