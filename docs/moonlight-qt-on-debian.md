# Moonlight Qt on Debian 13 (x86-64): source, version and DRM/KMS mode

This note records what was checked upstream before writing the install and kiosk
instructions. It was checked on 2026-12-06 against these sources:

| Source | Revision |
| --- | --- |
| `moonlight-stream/moonlight-qt` | tag `v6.2.0` = `de2467e433821664cdd2224aad8c89a625be1ad9` (released 2026-10-04) |
| `cgutman/moonlight-packaging` (upstream Debian packaging) | `b41279f26a8537229071a098767572b4226708c4` (2026-11-20), `debian/changelog` 6.2.0-1 |
| Debian 13 archive (packages.debian.org, sources.debian.org) | trixie, 2026-12-06 |
| Flathub `com.moonlight_stream.Moonlight` manifest | v6.2.0 on `org.kde.Platform` 6.11 |
| Cloudsmith `moonlight-game-streaming/moonlight-qt` APT repository | `dists/trixie`, dated 2026-10-04 |

## Decision

**Moonlight Qt 6.2.0, built as a Debian 13 amd64 `.deb` with upstream's own packaging
recipe (`moonlight-packaging`, target `amd64`/`trixie`, no extra qmake options), and
installed by Ansible from `artifacts/`.**

- Build: `scripts/build-moonlight-deb.sh` (Docker, pinned packaging commit, `COMMIT=v6.2.0`).
- Package: `moonlight-qt_6.2.0-1moonlightos5_amd64.deb` (upstream's `6.2.0-1` plus the two
  MoonlightOS patches below), binary `/usr/bin/moonlight-qt`.
- Install: role `moonlight`, which checks the SHA-256 and installs the runtime pieces that the
  package does not pull in (`libqt6opengl6` for EGLFS, fonts).

So yes, we need our own build, but it is upstream's recipe, not a fork or custom flags. Two small
quilt patches ride on top of it for the console ("MoonlightOS patches" below).

## Why a local build

| Upstream option | Usable on Debian 13 amd64 with direct DRM/KMS? | Evidence |
| --- | --- | --- |
| Debian archive package | No: there is no `moonlight` or `moonlight-qt` package in any suite | packages.debian.org search, 2026-12-06 |
| Official APT repository (Cloudsmith) | No: `trixie` has arm64/armhf packages (6.2.0-1), but `binary-amd64/Packages` is empty | `dists/trixie/main/binary-amd64/Packages` is 0 bytes |
| Official AppImage 6.2.0 | No: it is built with `CONFIG+=disable-libdrm CONFIG+=disable-wayland`, so it has no EGLFS/KMSDRM support and no Wayland | `scripts/build-appimage.sh` line 48-49: "We disable DRM support because linuxdeploy doesn't bundle the appropriate libraries for Qt EGLFS." |
| Official Flatpak 6.2.0 | Possible only for the fallback (cage) session; it is built for desktops (PulseAudio socket, KDE runtime) and direct KMS from a Flatpak is untested | Flathub manifest `finish-args` |
| **Upstream packaging recipe, target `amd64`/`trixie`** | **Yes** | `Dockerfile.amd64.trixie` + `scripts/build-package.sh` (`TARGET=desktop`); built in upstream CI (`.github/workflows`, matrix `trixie`/`amd64`) but not published (`do-release.sh` has no amd64 entry) |

What the `amd64`/`trixie` recipe produces (`moonlight-packaging/scripts/build-deps.sh`, `build-package.sh`, `debian/rules`):

- Moonlight linked against **Debian's Qt 6.8.2** (`qt6-base-dev`, `qt6-declarative-dev`).
- **SDL2 built from source with the KMSDRM video backend** (`--enable-video-kmsdrm`), linked statically.
- **FFmpeg built from source with VA-API hwaccels** for H.264, HEVC and AV1 (`--enable-hwaccel=hevc_vaapi` and others) plus `libdrm`, linked statically; libva itself is the system one.
- `qmake6 PREFIX=/usr moonlight-qt.pro` with no `CONFIG+=embedded` and no `CONFIG+=gpuslow` (the `desktop` target sets no `EXTRA_CONFIG`).
- A udev rule (`debian/moonlight-qt.udev`) that gives the `input` group and logind `uaccess` access to gamepad `hidraw` nodes, including Xbox One/Series controllers over Bluetooth.
- The binary is renamed to `/usr/bin/moonlight-qt`.

## Qt version

- `README.md` (v6.2.0), Linux build requirements: "Qt 6 is recommended, but Qt 5.12 or later is also
  supported". The 6.2.0 release notes say "Qt requirement updated to 5.12". The "Qt 6.11 SDK or later"
  line applies to Windows and macOS builds only.
- Debian 13 ships **Qt 6.8.2** (`qt6-base 6.8.2+dfsg-9+deb13u2`), which meets the requirement.
  Upstream's arm64 trixie package for 6.2.0 depends on `libqt6core6t64 (>= 6.8.2)`, so 6.8.2 is
  the Qt that upstream builds and ships against on trixie.
- On Debian 13 the Qt 6 EGLFS platform plugin and its KMS integration
  (`platforms/libqeglfs.so`, `egldeviceintegrations/libqeglfs-kms-integration.so`) are in the package
  **`libqt6opengl6`**, not in `libqt6gui6`. The `moonlight` role installs it and checks for both files.

## What `embedded` and `gpuslow` do (v6.2.0)

Both are qmake `CONFIG` options in `app/app.pro`. They only set preprocessor defines:

| qmake option | Define(s) | Effect in code |
| --- | --- | --- |
| `embedded` (`app.pro` 424-428) | `EMBEDDED_BUILD` | Used only in `WMUtils::isRunningDesktopEnvironment()` (`app/wm.cpp` 188-206): returns `false`. That hides windowed-mode and browser-link settings (`SettingsView.qml`, `hasDesktopEnvironment`), always shows the UI full screen (`main.qml`), and forces full-screen streaming (`session.cpp` 569, 909). README: "This build will lack windowed mode, Discord/Help links, and other features that don't make sense on an embedded device." |
| `gpuslow` (`app.pro` 439-443) | `GL_IS_SLOW` + `VULKAN_IS_SLOW` | `WMUtils::isGpuSlow()` returns `true` (`wm.cpp` 208-222). The renderer selection in `FFmpegVideoDecoder::createFrontendRenderer()` (`ffmpeg.cpp` 340-470) then tries the **direct DRM renderer** (hardware planes do the YUV-to-RGB conversion and scaling) before the EGL/GLES renderer, uses real (mode-setting) full screen and matches the display mode to the stream. README: "prefer direct KMSDRM rendering over GL/Vulkan renderers". |
| `glslow`, `vkslow` | `GL_IS_SLOW` or `VULKAN_IS_SLOW` alone | Same, per API. |

Neither option is needed to run on DRM/KMS, and both can be reproduced at run time:

- **Direct DRM/KMS works in any Linux build with libdrm.** `app/main.cpp` 528-570: when neither
  Wayland nor X11 is detected, Moonlight sets `QT_QPA_PLATFORM=eglfs` and
  `QT_QPA_EGLFS_ALWAYS_SET_MODE=1` itself, and then forces SDL's `kmsdrm` video driver (`main.cpp` 883-889).
  It also shares DRM master between Qt and SDL (`HAVE_DRM_MASTER_HOOKS`).
- `HAS_DESKTOP_ENVIRONMENT=0` overrides `isRunningDesktopEnvironment()` (`wm.cpp` 191). Without a window
  system that function already returns `false` in a non-embedded build, so under EGLFS a normal build
  behaves like `embedded`. We still set the variable so the cage fallback behaves the same way.
- `GL_IS_SLOW=1` / `VULKAN_IS_SLOW=1` override `isGpuSlow()` and the renderer choice (`wm.cpp` 212,
  `ffmpeg.cpp` 343-356). The 6.2.0 release notes document this: "GL_IS_SLOW=0/VULKAN_IS_SLOW=0 can be
  set at runtime to override this."
- On x86 the default is `isGpuSlow() == false` (only non-x86 Linux assumes a slow GPU).

Consequence for this project: one package, and the renderer is an A/B switch in Ansible
(`kiosk_prefer_drm_renderer` → `GL_IS_SLOW`), not a rebuild. The expected renderer lines in the log are:

| Setting | Expected log line |
| --- | --- |
| `GL_IS_SLOW=0` (default) | `Renderer 'EGL/GLES' with 'VAAPI' backend chosen` |
| `GL_IS_SLOW=1` | `Renderer 'DRM' with 'VAAPI' backend chosen` (falls back to EGL if the planes cannot take the format) |

On the M720q (Moonlight 6.2.0, 2026-12-07/08) the EGL line reads exactly `Renderer 'EGL/GLES' with
'VAAPI' backend chosen`. The phase 1 A/B kept EGL (about 7 ms lower rendering time and fewer frames
dropped for jitter than the DRM renderer; numbers in `group_vars/moonlight_clients.yml`).

## Other upstream facts used in the instructions

- **Logs:** on Linux, Moonlight logs to stderr (`LOG_TO_FILE` is only defined for Windows and macOS
  release builds, `main.cpp` 58-68), so the kiosk logs go to the journal. At the end of each stream it
  logs a `Global video stats` block (`ffmpeg.cpp` 305), with "Average decoding time", "Frames dropped by
  your network connection", "Frames dropped due to network jitter", "Average frame queue delay" and
  "Average rendering time (including monitor V-sync latency)".
- **VA-API init** is logged as `Using VAAPI accelerated renderer on KMSDRM` (`vaapi.cpp` 563).
- **Gamepad shortcuts** (`gamepad.cpp` 388-420): Start+Select+LB+RB ends the stream (back to the app
  grid); Select+LB+RB+X toggles the statistics overlay. `NO_GAMEPAD_QUIT=1` disables the quit combo.
  Keyboard: Ctrl+Alt+Shift+Q ends the stream, Ctrl+Alt+Shift+S toggles statistics.
- **Settings file:** QSettings with organisation "Moonlight Game Streaming Project" and application
  "Moonlight" (`main.cpp` 431-433), so `~/.config/Moonlight Game Streaming Project/Moonlight.conf`,
  keys in `[General]` (`streamingpreferences.cpp`). Bitrate is in kbps. The bitrate slider goes up to
  150 Mb/s unless "unlock bitrate" is set (`SettingsView.qml` 696).
- **CLI pairing:** `moonlight-qt pair <host> --pin <PIN>` (`cli/commandlineparser.cpp` 244-262). It runs
  a QML view (`CliPair.qml`), so it needs a display; `moonlightos-pair` runs it on tty1 like the kiosk.

## Debian 13 versions relevant to the client

| Package | trixie version |
| --- | --- |
| `qt6-base` | 6.8.2+dfsg-9+deb13u2 |
| `libqt6opengl6` (EGLFS) | 6.8.2+dfsg-9+deb13u2 |
| `intel-media-va-driver` (iHD) | 25.2.3+dfsg1-1 |
| `libva` | 2.22.0-3 |
| `firmware-intel-graphics` (non-free-firmware) | 20250410-2 |
| `cage` (fallback session) | 0.2.0-2 |
| Linux kernel (`linux-signed-amd64`) | 6.12.x |
| systemd | 257 |

## MoonlightOS patches

The package carries two patches on top of the pinned recipe and tag, kept in
`packaging/moonlight-qt/patches/` (a quilt `series` and DEP-3 headers):

| Patch | What it changes |
| --- | --- |
| `0001-quiet-cli-stream.patch` | `moonlight-qt stream` (the console's start app) draws only black (from the first frame) and the MoonlightOS logo (`/usr/share/plymouth/themes/moonlightos/logo.png`, scaled by width / 3840; one image above all launch screens, shown once the window has the screen's width, with no screen transitions) until the stream starts: no tool bar, no "Establishing connection" or "Starting ..." text and spinner. Dialogs, the menu and streams started from it are unchanged. Touches `app/gui/main.qml`, `CliStartStreamSegue.qml` and `StreamSegue.qml` (OpenSpec change `quiet-stream-launch`). |
| `0002-hide-kmsdrm-cursor.patch` | Creating any SDL window makes SDL's KMSDRM backend show its default mouse cursor in the top-left corner, until Moonlight captures input. Both the start-up decoder probe's test window and the stream window did this. The cursor is hidden right after each is created on KMSDRM; Moonlight's input handler shows it again when a mouse needs it (upstream's FIXME in `app/streaming/input/input.cpp`). Touches `app/streaming/session.cpp` and `streamutils.cpp`. |

How it gets into the package: `scripts/build-moonlight-deb.sh` copies the recipe's `debian/` to a
temporary overlay, adds the patches as `debian/patches/`, prepends a changelog entry
`<upstream>-1moonlightos<N>` (`MOONLIGHTOS_REVISION`) and mounts the overlay as `/opt/debian`. The
recipe's `debian/source/format` is `3.0 (quilt)`, so `debuild` applies the series and stops if a
patch does not apply. `--overlay-only` prepares the overlay and prints its path without building.
`ansible/tests/test-moonlight-patch.py` checks the series; with `MOONLIGHT_SRC` set to a
moonlight-qt checkout of the pinned tag it also dry-runs it there.

Qt keeps compiled QML in a disk cache
(`~moonlight/.cache/Moonlight Game Streaming Project/Moonlight/qmlcache`) and reuses an entry as
long as the QML's timestamp is unchanged. The changelog entry has a fixed date, which becomes
`SOURCE_DATE_EPOCH` and so the timestamp of every file in the package, the same for all
`1moonlightos<N>` revisions. So a new revision with changed QML would keep running the old QML. The
moonlight role therefore removes that cache whenever it installs the package (handler
`Clear Moonlight QML cache`, before the kiosk restarts). After installing a package by hand, remove
the cache yourself. C++ changes are not affected.

Rolling back to the unpatched package: set `moonlight_package_revision: "1"` and the old checksum,
run the playbook, then on the client `sudo apt install --allow-downgrades
/var/cache/moonlightos/moonlight-qt_6.2.0-1_amd64.deb` (apt does not downgrade by itself), remove
the QML cache above and restart the kiosk.

## Updating Moonlight later

1. Read the new release notes and check that `moonlight-packaging` has a matching `debian/changelog` entry.
2. Update `PACKAGING_COMMIT` and `MOONLIGHT_REF` in `scripts/build-moonlight-deb.sh`, and
   `moonlight_version` / `moonlight_package_revision` / `moonlight_deb_sha256` in
   `ansible/inventory/group_vars/moonlight_clients.yml`.
3. Refresh the MoonlightOS patches on the new tag: in a moonlight-qt checkout run
   `MOONLIGHT_SRC=<checkout> python3 ansible/tests/test-moonlight-patch.py`; if a patch no longer
   applies, apply it by hand (`quilt push`, fix the rejects, `quilt refresh`), copy it back to
   `packaging/moonlight-qt/patches/`, and check the QML change still does what its header says.
   Start the revision at `1moonlightos1` again for a new upstream version, and raise the number for
   every patch change on the same version.
4. Re-run the phase 1 checks (renderer line, decode time) before keeping the new version.
