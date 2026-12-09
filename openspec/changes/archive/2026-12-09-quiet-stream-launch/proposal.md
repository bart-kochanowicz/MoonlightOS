# Proposal

## Why

With console mode (`console-loading-screen`), the client goes from the loading screen straight to
the start app, but for about 2 s Moonlight's own window shows in between:
- its tool bar on a grey background;
- "Establishing connection to PC...";
- "Starting Steam Big Picture..." with a spinner.

The owner saw this on 2026-12-09 and asked to go straight to Big Picture. Nothing in Moonlight's
settings hides these screens. Moonlight 6.2.0 draws them for every launch from the command line
(`moonlight-qt stream`), because the same window would show an error.

## What Changes

- A small patch to Moonlight Qt 6.2.0's QML, applied only to command-line stream launches (the
  `stream` command, which only the console's start app uses):
  - the window is black and has no tool bar from the first frame;
  - the connection and "Starting ..." stages show the MoonlightOS logo centred on black, scaled
    like on the loading screen, instead of text and a spinner;
  - error dialogs, and the dialog that asks to quit another app on the host, stay as they are.
- A second patch hides SDL's mouse cursor, which its KMSDRM backend shows in the top-left corner when
  the stream window is created, until Moonlight captures input. The owner saw it on the black screen
  on 2026-12-09, after the first patch removed the grey UI that had hidden it. This adds one C++
  hunk to `app/streaming/session.cpp`.
- The menu, and streams started from the menu, look as before.
- The patch is a Debian quilt patch (`debian/patches/`). The build script copies the pinned
  packaging recipe's `debian/` directory, adds the patch and a changelog entry, and builds as before.
  The package version becomes `6.2.0-1moonlightos5` (`1moonlightos1` to `4` were earlier rounds tested on the client); `moonlight_package_revision` and the checksum in
  `group_vars` follow.
- `docs/moonlight-qt-on-debian.md` documents the patch, and what to check when Moonlight is upgraded.

Out of scope:
- hiding error dialogs;
- patching anything else in Moonlight;
- the host's own Big Picture start-up (Steam's screen, drawn on the PC);
- upgrading Moonlight.

Phase: **phase 3**, after `console-loading-screen`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `moonlight-package`: the build applies MoonlightOS patches on top of the pinned recipe and marks
  the version with a `moonlightos` suffix. A new requirement covers the quiet command-line stream
  launch.

## Impact

- Code and docs:
  - `scripts/build-moonlight-deb.sh`: overlay `debian/` directory, patch series, changelog entry;
  - new `packaging/moonlight-qt/patches/` holding the patch and its series file;
  - `ansible/inventory/group_vars/moonlight_clients.yml` (revision and checksum);
  - `ansible/roles/moonlight/`: a handler that clears Qt's QML disk cache when the package
    changes, since every MoonlightOS revision carries the same QML timestamp;
  - docs.
- Builds: the package build has to run once (Docker, slow), and again for every Moonlight upgrade.
  An upgrade has to check that the patch still applies.
- [HW] checks:
  - a wake and a cold boot in console mode show the loading screen, then the logo on black, then
    Big Picture, and no Moonlight window chrome or text;
  - a wrong app name still shows Moonlight's error dialog;
  - a stream started from the menu still shows Moonlight's normal "Starting ..." screen.
