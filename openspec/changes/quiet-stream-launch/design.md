# Design

## Context

What Moonlight Qt 6.2.0 draws when it is started as `moonlight-qt stream <host> <app>` (sources at
tag `v6.2.0`):
- `app/main.cpp` sets `initialView` to `qrc:/gui/CliStartStreamSegue.qml`. `app/gui/main.qml` then
  creates its window. The window carries a `header: ToolBar` and, with the Material 3 theme, a grey
  background (`Material.background = "#303030"` in `doEarlyInit()`). After that it pushes the
  initial view.
- `CliStartStreamSegue.qml` hides the tool bar in `StackView.onActivated`, which comes after the
  first frames have shown it. It shows a spinner and a label, "Establishing connection to PC..." and
  "Loading app list...". Its `ErrorMessageDialog` and `quitAppDialog` handle failures and another
  running app.
- When the session is created, `StreamSegue.qml` (pushed with `quitAfter: true`) shows a spinner and
  "Starting <app>...". Then the stream takes the screen. Its error dialog shows launch errors.

How we build the package:
- `scripts/build-moonlight-deb.sh` runs the pinned recipe (`cgutman/moonlight-packaging` at
  `b41279f`). Its `build-package.sh` clones Moonlight at `$COMMIT`, makes the source tarball,
  extracts it, copies `/opt/debian` (bind-mounted read-only from our checkout of the recipe) and
  runs `debuild -us -uc`.
- The recipe's `debian/source/format` is `3.0 (quilt)`, so `debuild` applies `debian/patches/series`.

## Goals / Non-Goals

**Goals:**
- No Moonlight chrome or text between the loading screen and the stream on a `stream` launch.
- Upstream source and recipe stay untouched and pinned. The change is one patch file that is easy to
  check on an upgrade.

**Non-Goals:**
- Any change to the menu, to streams started from the menu, or to dialogs.

## Decisions

**1. Detect the command-line launch from `initialView`.** `main.qml` already has the context
property `initialView`. When it is `qrc:/gui/CliStartStreamSegue.qml`:
- the window background is black;
- `header.visible` starts false (bound at creation, so it never shows);
- `doEarlyInit()` skips the grey override.

`CliStartStreamSegue.qml` and `StreamSegue.qml` (when `quitAfter` is true, which only the CLI segue
sets) replace their spinner and label `Row` with an `Image` of the logo. It uses the file URL
`file:///usr/share/plymouth/themes/moonlightos/logo.png`, `fillMode: Image.PreserveAspectFit`, width
`implicitWidth * parent.width / 3840` and `anchors.centerIn: parent`. A missing file gives an image
of size 0, so the screen is black. The hint text at the bottom of `StreamSegue` is hidden for
`quitAfter`.
- Rejected: a new command-line option (`--quiet`) in C++. A bigger patch, and the kiosk only ever
  runs `stream` this way.
- Rejected: Moonlight's own `--no-...` options. None of them hides these screens in 6.2.0.

**1a. First frames** (from a video of the second hardware test, 10 frames a second). Two things
showed for a frame or two at the hand-off:
- Material's own background, `#303030`: `doEarlyInit()` sets the colour from JavaScript, after
  the window's first frames. A declarative `background: Rectangle` on the window now makes it black
  from the first frame on a quiet launch, and keeps `Material.backgroundColor` otherwise.
- The logo out of place: the window starts at 1280x600 and only then goes full screen. The logo
  images are visible only once `window.visibility === Window.FullScreen`.
- A third test video (`1moonlightos3`) still showed two logos for a frame. It came after the
  centred logo, so it was StackView's push transition, which slides `StreamSegue` in over
  `CliStartStreamSegue`. On a quiet launch both pushes (the initial view in `main.qml` and the
  segue) now use `StackView.Immediate`.
- The owner still saw a transition with `1moonlightos4`. The per-screen logos are therefore
  replaced by one `Image` in `main.qml`, above the `StackView` (`z: 1`) and below the overlay where
  dialogs live, so no screen change can move or duplicate it. It shows only once
  `window.width === Screen.width`. The video of the second test had put the stray logo exactly at
  the centre of a 1280-wide window, so `visibility` alone was not enough.
- With `1moonlightos5` the TV still showed a light frame and two sliding logos. Changing
  `QT_QPA_EGLFS_ALWAYS_SET_MODE` and `GL_IS_SLOW` by hand did not help. Then every frame Moonlight
  put on the primary plane was grabbed from its framebuffer (GETFB2, PRIME export, mmap, X-tile
  layout). They showed `1moonlightos1`'s QML: a dark Material 3 frame (`#1C1B1F`, the light frame
  on the TV) and two pushes with Material's half-width slide. The reason is decision 5.
  After the QML cache was cleared, the frames were as designed: the logo in the same place as on the
  loading screen, on black from the first frame, and no movement until the stream.

**1b. Hide SDL's cursor on KMSDRM** (added after the first hardware test). In SDL 2 (the recipe's
`SDL2`, `src/video/kmsdrm/SDL_kmsdrmmouse.c`), `KMSDRM_CreateWindow` calls `KMSDRM_InitMouse`, which
sets and shows a default cursor on the CRTC's cursor plane at (0,0). It stays until Moonlight
captures input for the stream. `0002-hide-kmsdrm-cursor.patch` calls `SDL_ShowCursor(SDL_DISABLE)`
right after `m_InputHandler->setWindow(m_Window)` in `Session::exec` when the video driver is
`KMSDRM`, and the same after `StreamUtils::createTestWindow` creates the decoder probe's window at
start-up. The video of the second test showed that the probe's window alone already put the cursor
on screen, before the stream window existed. That is what upstream's FIXME in
`SdlInputHandler::~SdlInputHandler` asks for. The input
handler keeps calling `SDL_ShowCursor` for mouse capture as before, so a mouse still works in a
stream. The patch is not limited to `stream` launches: the cursor blinks on any KMSDRM stream start.
- Rejected: an SDL hint or an environment variable. SDL 2's KMSDRM backend has none for the
  default cursor.

**2. Logo path hard-coded, not passed in.** QML has no access to the environment without C++
changes. The path belongs to the boot role's theme, which is installed whenever the loading screen
exists; without the splash the console shows black anyway, and black is what the patch then draws.

**3. Quilt patches in an overlay of `debian/`.** The patches are kept in the repository as
`packaging/moonlight-qt/patches/0001-quiet-cli-stream.patch` and `0002-hide-kmsdrm-cursor.patch`,
with a `series` file next to them. Its
paths are relative to the source tree (`a/app/gui/...`, applied with `-p1`). The build script:
1. copies `$work_dir/debian` to a temporary `debian/` overlay and adds `patches/` from the repository;
2. prepends a changelog entry `6.2.0-1moonlightos5` ("MoonlightOS: quiet command-line stream
   launch");
3. mounts the overlay as `/opt/debian`.

A patch that does not apply makes `dpkg-source` fail, so `debuild` and the whole build fail. The
revision suffix is `1moonlightos<N>` and goes up for every patch change, so apt sees each one as
newer than `6.2.0-1`.
- Rejected: forking Moonlight or the packaging repository. It would have to be kept in sync by hand.
- Rejected: patching inside the container with a custom entrypoint. It works, but changes the
  recipe's flow and hides the patch from Debian's own tooling.

**4. Local check of the patch.** A test, `ansible/tests/test-moonlight-patch.py`, runs when a
Moonlight checkout at `v6.2.0` is available through the `MOONLIGHT_SRC` variable, and is skipped
otherwise. It checks that `patch -p1 --dry-run` applies the series cleanly. It also checks the
patch's own structure:
- only the three QML files are touched;
- the logo path is right;
- there are no changes to dialogs.

**5. Clear Qt's QML disk cache when the package changes.** Qt 6 caches compiled QML per user
(`~/.cache/Moonlight Game Streaming Project/Moonlight/qmlcache`). It reuses an entry while the
source's timestamp is the same. The build's changelog entry has a fixed date (for a reproducible
checksum). That date becomes `SOURCE_DATE_EPOCH` and so the timestamp of the QML in the package's
resources, the same for every `1moonlightos<N>`. On the client, the kiosk user's cache was last
written by `1moonlightos1`, so revisions 2 to 5 ran only their C++ changes.

The moonlight role now notifies a `Clear Moonlight QML cache` handler (remove
`moonlight_qml_cache_dir`) when it installs or reinstalls the package. The handler is defined before
the kiosk role's `Restart kiosk`, so it runs first. The next start compiles the QML again, which
takes a moment once.
- Rejected: a changelog date per build. It would make the checksum depend on the build time, and a
  rollback between two MoonlightOS revisions would still hit the stale cache.
- Rejected: `QML_DISABLE_DISK_CACHE=1`. Every launch would compile all of Moonlight's QML.

## Risks / Trade-offs

- [A Moonlight upgrade changes these QML files] → the build fails at the patch, and
  `docs/moonlight-qt-on-debian.md` says how to refresh it. The upgrade is a separate change anyway
  (pinned versions).
- [The logo file moves or changes size] → the patch scales by width / 3840 like the theme; a moved
  file gives black.
- [A dialog is hidden by mistake] → the dialogs are separate items that the patch does not touch;
  the [HW] list includes a wrong app name.
- [Building takes long on Apple Silicon (emulation)] → it runs once per patch or upgrade, not per
  deploy.

## Migration Plan

Build the package, put the printed checksum and the new revision in `group_vars`, and run the
playbook. apt installs `6.2.0-1moonlightos1` over `6.2.0-1`, and the kiosk (or the console
supervisor) restarts. Rollback: set the revision back to `1` with the old checksum (the old `.deb`
stays in `artifacts/`) and run the playbook. apt does not downgrade by itself, so the rollback also
needs `sudo apt install --allow-downgrades /var/cache/moonlightos/<old .deb>` on the client
(documented in `docs/moonlight-qt-on-debian.md`).
