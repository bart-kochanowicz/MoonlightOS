# Tasks

## 1. Patch [LOCAL]

- [x] 1.1 Write `packaging/moonlight-qt/patches/0001-quiet-cli-stream.patch` (and `series`) against Moonlight Qt `v6.2.0` as in design.md decision 1:
  - `main.qml`: a black background and no header when `initialView` is the CLI stream segue;
  - `CliStartStreamSegue.qml`: the logo instead of the spinner and label;
  - `StreamSegue.qml` (for `quitAfter`): the logo instead of the spinner and label, and no hint text.

  Verify with `patch -p1 --dry-run` on a fresh `v6.2.0` checkout
- [x] 1.2 Add `ansible/tests/test-moonlight-patch.py`:
  - with `MOONLIGHT_SRC` set: the series applies cleanly;
  - always: only the three QML files are touched, the logo path is `/usr/share/plymouth/themes/moonlightos/logo.png`, and no dialog is changed.

  Verify that `scripts/validate.sh` runs it

- [x] 1.3 Add `packaging/moonlight-qt/patches/0002-hide-kmsdrm-cursor.patch` (design.md decision 1b): `SDL_ShowCursor(SDL_DISABLE)` after the test window and the stream window are created on KMSDRM; and in 0001 a black window background from the first frame and the logo only in full screen (decision 1a). Verify with `patch -p1 --dry-run` after 0001 on a fresh `v6.2.0` checkout and with `test-moonlight-patch.py` (each patch touches only its files; the hunk is limited to KMSDRM)

## 2. Build [LOCAL]

- [x] 2.1 `scripts/build-moonlight-deb.sh`:
  - build an overlay of the recipe's `debian/` with `packaging/moonlight-qt/patches/` as `debian/patches/`;
  - add a `6.2.0-1moonlightos1` changelog entry;
  - mount the overlay as `/opt/debian`;
  - add a `MOONLIGHTOS_REVISION` variable (default `1moonlightos5`).

  Verify with bash -n and shellcheck, and by reading the generated overlay with a `--overlay-only` dry run that stops before Docker
- [x] 2.2 Run the package build (Docker) and verify that it produces `artifacts/moonlight-qt_6.2.0-1moonlightos5_amd64.deb`. Verify in the build log that quilt applied both patches, and with `dpkg-deb -I` that the version is `6.2.0-1moonlightos5`
- [x] 2.3 Set `moonlight_package_revision: "1moonlightos5"` and the printed `moonlight_deb_sha256` in `ansible/inventory/group_vars/moonlight_clients.yml`. Verify that `scripts/validate.sh` passes

- [x] 2.4 Moonlight role (design.md decision 5): a `Clear Moonlight QML cache` handler removes `moonlight_qml_cache_dir`, and it is notified by the package install and reinstall before `Restart kiosk`. Verify with `scripts/validate.sh` (ansible-lint, syntax check)

## 3. Documentation [LOCAL]

- [x] 3.1 `docs/moonlight-qt-on-debian.md`: what the patch changes, how the overlay works, how to refresh the patch on an upgrade (apply with quilt on the new tag, `quilt refresh`, bump the revision), and how to roll back (`apt install --allow-downgrades` of the old package). `README.md`: the package now carries one MoonlightOS patch. Verify by reading
- [x] 3.2 Run `scripts/validate.sh`; verify it ends with `All local checks passed.`

## 4. On the client [HW]

- [x] 4.1 Run the playbook twice; verify `dpkg -s moonlight-qt` shows `6.2.0-1moonlightos5` and the second run reports `changed=0`
- [x] 4.2 In console mode, wake with the pad. Verify the loading screen, then the logo on black, then Big Picture, with no tool bar, text or spinner from Moonlight (AC-KIOSK-CONSOLE-WAKE). Repeat for a cold boot
  - 2026-12-09, `1moonlightos5` after clearing the stale QML cache by hand (design.md decision 5): the owner confirmed a pad wake looks right. Frames grabbed from the framebuffer show the logo on black, unmoved, until the stream. A cold boot with the PC asleep looked the same (owner). Not yet seen on hardware: the `Clear Moonlight QML cache` handler, which runs on the next package change
- [x] 4.3 Set a wrong app name once: Moonlight's error dialog shows on black, and closing it continues as `console-loading-screen` describes (2026-12-09, with its test 7.6: the error dialog showed on black, then one retry, then the menu)
- [x] 4.4 Open the menu (Start+Select+LB+RB) and start a stream from it: Moonlight's usual "Starting ..." screen shows (2026-12-09: owner confirmed the usual "Starting Steam Big Picture..." screen)

## Workflow follow-up

- Merge after `console-loading-screen`. The patch also works without it, since it only changes `stream` launches, but nothing else runs them.
- Archive after the [HW] group passes.
