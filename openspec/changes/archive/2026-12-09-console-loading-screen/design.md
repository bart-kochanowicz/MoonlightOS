# Design

## Context

What the client does today with a start app:

- **Boot.** Plymouth shows the logo (script theme, logo only). `moonlight-kiosk.service` deactivates
  Plymouth in `ExecStartPre=` and starts the Moonlight menu. `plymouth-quit.service` quits Plymouth
  with `--retain-splash` once Moonlight's first frame replaces the logo (`plymouth-handoff-wait`).
  `moonlightos-start-app.service` (`kiosk-start-app`, root) waits for the host and sends Wake-on-LAN.
  When the host answers, it writes a marker and restarts the kiosk. `kiosk-session` (kiosk user)
  finds the marker, runs `moonlight-qt stream <host> <app>`, and then `exec`s the menu.
- **Wake.** The menu that was on screen at suspend comes back, and the same start-app run follows.
- **Moonlight 6.2.0 CLI stream** (`app/gui/StreamSegue.qml`, `app/streaming/session.cpp`). After a
  stream without an error, the process quits by itself: a quit with Start+Select+LB+RB, or a graceful
  end from the host. A graceful end logs `Connection terminated: 0`; a quit from the controller logs
  no such line. After an error, Moonlight shows a dialog and quits once it is closed. Before
  connecting, it shows its own "Starting..." screen (`CliStartStreamSegue.qml`).
- **Plymouth** can be started again after boot: systemd does this for the power-off splash
  (`plymouthd --mode=shutdown`, then `plymouth show-splash`). The script plugin supports a refresh
  callback for animation and a message callback for text.

## Spike results (2026-12-09, on the client, owner at the TV)

- **1.1.** With the kiosk stopped, the console ran `plymouthd --mode=boot --attach-to-session
  --pid-file=/run/plymouth/pid` and `plymouth show-splash`, and the logo appeared on the TV
  (Plymouth's framebuffer on the plane in debugfs). Then it ran `plymouth deactivate`, started the
  kiosk, ran `plymouth-handoff-wait` and `plymouth quit --retain-splash`. The logo went straight to
  the Moonlight menu: no gap, no text.
- **1.2.** With the splash shown, the console ran `systemctl suspend`, and the owner woke it with the
  pad. The logo was the first picture after the wake and stayed. `plymouth --ping` still answered,
  and Plymouth's framebuffer was still on the plane.
- **1.3.**
  - **Loader:** a test theme with three pulsing dots (`Plymouth.SetRefreshFunction`) showed them
    under the logo, and the owner liked them. Plymouth's script plugin cannot draw shapes, so the
    dot is a 64 px white disc, `dot.png`, scaled with the screen; decision 6 changes accordingly.
  - **Message:** the message line needs `plymouth-label` (label-pango plugin) and a font. Neither
    is installed by default, so the boot role installs `plymouth-label` and `fonts-dejavu-core`.
    The script must keep the text image and its sprite in `global.` variables: a function's
    locals are freed when it returns, and the text vanishes. Afterwards `plymouth display-message
    --text=...` drew the line, readable from the sofa, and `plymouth hide-message` removed it.
  - **After a resume:** the dots were there and the message was hidden.
  - **At boot:** with `update-initramfs -u`, the theme, `dot.png` and the label plugin are in the
    initramfs. The boot went from the logo to the menu with no black gap. Today the kiosk
    deactivates Plymouth 1.2 s after Plymouth starts, so at boot the dots stop when the kiosk
    starts; in console mode the kiosk starts only when the host answers.
  - **Left on the client until the playbook replaces them:** the spike theme (backup of the old
    script in `/root/spike-moonlightos.script.orig`), `plymouth-label` and `fonts-dejavu-core`.

## Goals / Non-Goals

**Goals:**
- Moonlight runs only to stream the start app, or as the menu when that was asked for (or forced by
  repeated ends). Otherwise Plymouth's loading screen owns the display.
- One component decides what runs on the display, so boot, resume, sleep and the end of a stream all
  follow the same rules.
- Without a start app, nothing changes.

**Non-Goals:**
- Patching Moonlight (its "Starting..." screen and dialogs stay).
- A new graphics program: Plymouth is already on the client and themed.

## Decisions

**1. Supervisor `kiosk-console` (root, `moonlightos-console.service`) replaces `kiosk-start-app`.**
It is a long-running Python helper (standard library). It runs in the following states:
- `loading`: the kiosk is stopped and Plymouth shows the loading screen. The supervisor waits for the
  link and the host, and sends Wake-on-LAN every 5 s, as `kiosk-start-app` does today. After
  `kiosk_start_host_wait_sec` it sends the message line, then keeps waiting. Meanwhile it reads the
  pad for the menu combo.
- `stream`: it writes mode `stream` to `/run/moonlightos/kiosk/mode`, deactivates Plymouth, starts
  the kiosk and lets `plymouth-handoff-wait` plus `plymouth quit --retain-splash` hand the screen to
  Moonlight. Then it follows the kiosk unit until it stops.
- `menu`: it writes mode `menu` and starts the kiosk; the kiosk runs the menu. When the kiosk stops
  in this mode ("Exit", a crash), the supervisor starts it again after `kiosk_restart_sec`.

It is restarted after every resume by `moonlightos-console-resume.service` (`After=` the sleep
targets, `WantedBy=` them). It starts in `loading`, unless maintenance mode is on: then it quits
Plymouth and idles.
- Rejected: keep `kiosk-start-app` and let `kiosk-session` wait for the host itself. The kiosk user
  cannot drive Plymouth (root), and the kiosk unit's `ExecStartPre=` deactivates Plymouth at start,
  which would freeze the loader for the whole wait.
- Rejected: a separate program to draw the loading screen (fbdev or DRM from Python). That is a second
  look and a second hand-off to maintain, while Plymouth already does both at boot.

**2. Kiosk unit in console mode.** With a start app, the role renders the kiosk unit with
`Restart=no`, and nothing pulls it in at boot (no `WantedBy=`): the supervisor starts it.
`StartLimitBurst=`, `StartLimitIntervalSec=` and `OnFailure=getty@tty1` stay, so a kiosk that fails
over and over still ends at a login prompt. With `Restart=no`, a single crash or error exit also
leaves the unit `failed`, and it may still be started again. So the supervisor stops only when
systemd refuses the start (the unit's `Result` is `start-limit-hit`). The supervisor also stops a
kiosk left running when it starts, so restarting it applies new settings in the menu too. Without
a start app, the unit is rendered as today.

**3. `kiosk-session` modes and outcome.** In console mode, `kiosk-session` reads
`/run/moonlightos/kiosk/mode`:
- `menu` (or a missing file): `exec` the menu as today.
- `stream`: run `moonlight-qt stream <host> <app>` and copy its log to the journal and to
  `$XDG_RUNTIME_DIR/stream.log`. Then pick an outcome:
  - `quit`: exit status 0 and no `Connection terminated` line. The session writes outcome `quit`,
    sets the mode to `menu` and `exec`s the menu itself, so the quit combo opens the menu at once.
  - `host-ended`: a line `Connection terminated: 0`.
  - `error`: any other line, a non-zero exit, or the `stream` command failing to launch.

  For `host-ended` and `error`, the session writes the outcome to `/run/moonlightos/kiosk/outcome`
  and exits 0. The supervisor reads the outcome when the unit stops. Each outcome counts towards
  "twice within 2 minutes" (for host ends) or "twice in a row" (for errors). On the first one, the
  supervisor goes back to `loading`; on the second, it goes to `menu`.

**4. Before every suspend: `moonlightos-console-sleep.service`.** It has `Before=sleep.target`,
`WantedBy=sleep.target`, `DefaultDependencies=no` and `TimeoutStartSec=5`, like the sleep event
unit. It:
1. stops the kiosk (that ends a running stream, so no dialog is left over);
2. starts Plymouth if it is not running (`plymouthd --mode=boot --attach-to-session`);
3. shows the splash.

The screen therefore holds the loading screen across the suspend, and it is the first thing the TV
shows after the wake. `pad-sleep` (Home hold during a stream) and `host-sleep` no longer restart the
kiosk in console mode: they leave that to this unit. `moonlightos.conf` gets
`MOONLIGHTOS_CONSOLE=1`, which both read.
- Rejected: start Plymouth after the resume. The TV would show the old Moonlight frame first.

**5. Plymouth helper `moonlightos-splash` (root, boot role).** It runs `show` (start `plymouthd` if
needed, `show-splash`), `message <text>` (`plymouth display-message`, empty to clear) and `handoff`
(`deactivate` now; quit with `--retain-splash` after `plymouth-handoff-wait`). The boot path keeps
its units; the supervisor and the sleep unit use the helper.

**6. Theme.** `moonlightos.script` gets three dots under the logo that pulse in turn
(`Plymouth.SetRefreshFunction`, about 50 frames a second). It gets a message callback
(`Plymouth.SetDisplayMessageFunction`) that draws one line of `Image.Text` in grey under the dots,
and `Plymouth.SetHideMessageFunction` to clear it. Plymouth cannot draw shapes, so the dot is an
image, `dot.png`: a white disc with an anti-aliased edge, made by `scripts/make-loader-dot.py`. It
scales with the screen like the logo. The text needs `plymouth-label` and `fonts-dejavu-core`,
which the boot role installs. The text sprite is kept in `global.` variables (see the spike). The
boot splash shows the same loader.

**7. The menu combo on the loading screen.** The supervisor opens the pad's event device (the same
udev match as `pad-guide`: `ID_VENDOR_ID`/`ID_MODEL_ID`) and watches for `BTN_START`, `BTN_SELECT`,
`BTN_TL` and `BTN_TR` all held at once. It does not grab the device, and it only reads while in
`loading`. The combo is the one Moonlight uses to quit a stream, so there is one "menu" gesture
everywhere.

**8. Pairing and maintenance.**
- `moonlightos-pair` stops the supervisor before it stops the kiosk, and starts it again afterwards.
- `moonlightos-maintenance on` stops it. While maintenance mode is on, the supervisor keeps the kiosk
  stopped and quits Plymouth, so the getty prompt is visible.

**9. Text cursor.** The kernel line hides the text cursor during boot
(`vt.global_cursor_default=0`), and `moonlightos-cursor.service` sets the default back to 1 once
Plymouth is gone, so login prompts get one. The kiosk unit disallocates tty1 when it stops
(`TTYVTDisallocate=yes`), and a new allocation takes the default. In console mode the kiosk stops
before every suspend, so a cursor blinked in the top-left corner at the wake (seen on the client on
2026-12-09). The supervisor therefore sets the default to 0 when it starts and before a suspend. A
drop-in for `getty@tty1` (`moonlightos-cursor.conf`, console mode only) sets it to 1 before every
login prompt, for maintenance mode and the crash-loop fallback.

## Risks / Trade-offs

- [Plymouth started after boot may not take the display, may not animate, or may not hand over to
  EGLFS the way it does at boot] → the first task is a spike on the client, run by hand. Results go
  into this design before any code. If Plymouth cannot be shown again, the fallback is a black screen
  with no menu (still the main goal), and the design is revised.
- [Holding the loading screen across a suspend needs the plane kept] → the spike checks this; if the
  picture is lost, the screen is black until the supervisor shows the splash again after the resume.
- [A second program reads the pad while Moonlight runs] → the supervisor reads it only in `loading`,
  when Moonlight is not running.
- [More moving parts than the marker] → every decision lives in the supervisor, and helper tests
  cover it with stubs for `systemctl`, `plymouth`, the host and the pad. The [HW] list covers each
  path.
- [The kiosk unit no longer starts by itself] → if the supervisor crashes, systemd restarts it
  (`Restart=on-failure`). A `systemctl start moonlight-kiosk` by hand still works, because a missing
  mode file means the menu.

## Migration Plan

Roll out with the playbook. It removes `moonlightos-start-app.service`, installs the supervisor and
its sleep and resume units, renders the kiosk unit for console mode and restarts the supervisor. That
switches the TV to the loading screen and then to the stream. Rollback: unset `kiosk_start_host` (or
revert the change) and run the playbook; the kiosk returns to today's unit and the menu.
