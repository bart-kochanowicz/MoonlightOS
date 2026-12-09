#!/usr/bin/env python3
"""Local check of the MoonlightOS patches to Moonlight Qt. Run by scripts/validate.sh.

    python3 ansible/tests/test-moonlight-patch.py
    MOONLIGHT_SRC=/path/to/moonlight-qt python3 ansible/tests/test-moonlight-patch.py

Always: the series names existing patches, each patch touches only the QML files it is meant to,
uses the console logo's path, and leaves the dialogs alone. With MOONLIGHT_SRC pointing at a
moonlight-qt checkout of the pinned tag (v6.2.0), the series must also apply there with
"patch -p1 --dry-run", as quilt will in the package build.
"""

import os
import re
import shutil
import subprocess
import unittest

PATCHES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "packaging",
                       "moonlight-qt", "patches")
ALLOWED_FILES = {
    "0001-quiet-cli-stream.patch": {"app/gui/main.qml", "app/gui/CliStartStreamSegue.qml",
                                    "app/gui/StreamSegue.qml"},
    "0002-hide-kmsdrm-cursor.patch": {"app/streaming/session.cpp", "app/streaming/streamutils.cpp"},
}
LOGO = "file:///usr/share/plymouth/themes/moonlightos/logo.png"


def series():
    with open(os.path.join(PATCHES, "series"), encoding="ascii") as source:
        return [line.strip() for line in source if line.strip() and not line.startswith("#")]


def read(name):
    with open(os.path.join(PATCHES, name), encoding="utf-8") as source:
        return source.read()


class PatchSeriesTest(unittest.TestCase):
    def test_series_lists_existing_patches(self):
        names = series()
        self.assertEqual(names, list(ALLOWED_FILES))
        for name in names:
            self.assertTrue(os.path.isfile(os.path.join(PATCHES, name)), name)

    def test_patches_have_a_dep3_header(self):
        for name in series():
            header = read(name).split("\n---\n", 1)[0]
            for field in ("Description:", "Author:", "Forwarded:", "Last-Update:"):
                self.assertIn(field, header, name)

    def test_each_patch_touches_only_its_files(self):
        for name in series():
            text = read(name)
            self.assertEqual(set(re.findall(r"^\+\+\+ b/(\S+)$", text, re.M)), ALLOWED_FILES[name], name)
            self.assertEqual(set(re.findall(r"^--- a/(\S+)$", text, re.M)), ALLOWED_FILES[name], name)

    def test_cursor_is_hidden_only_on_kmsdrm(self):
        added = [line[1:] for line in read("0002-hide-kmsdrm-cursor.patch").splitlines()
                 if line.startswith("+") and not line.startswith("+++")]
        code = [line.strip() for line in added if not line.strip().startswith("//")]
        hunk = ['if (QString(SDL_GetCurrentVideoDriver()) == "KMSDRM") {',
                "SDL_ShowCursor(SDL_DISABLE);", "}", ""]
        self.assertEqual(code, hunk * 2)  # test window and stream window

    def test_logo_path_and_quiet_switches(self):
        text = read("0001-quiet-cli-stream.patch")
        added = "\n".join(line[1:] for line in text.splitlines() if line.startswith("+") and not line.startswith("+++"))
        self.assertEqual(added.count(LOGO), 1)  # one logo in main.qml, above every launch screen
        self.assertIn('initialView === "qrc:/gui/CliStartStreamSegue.qml"', added)
        self.assertIn("visible: !window.moonlightosQuietLaunch", added)
        self.assertIn("visible: !quitAfter", added)
        # Black from the first frame, and the logo only once the window is full screen.
        self.assertIn('color: window.moonlightosQuietLaunch ? "black" : window.Material.backgroundColor', added)
        self.assertIn("window.width === Screen.width", added)
        # No slide between the launch screens (the initial view and the stream segue).
        self.assertEqual(added.count("StackView.Immediate : StackView.Transition"), 2)

    def test_dialogs_are_not_changed(self):
        text = read("0001-quiet-cli-stream.patch")
        changed = [line for line in text.splitlines()
                   if line[:1] in "+-" and not line.startswith(("+++", "---"))]
        for line in changed:
            self.assertNotRegex(line, r"Dialog", line)


@unittest.skipUnless(os.environ.get("MOONLIGHT_SRC"), "MOONLIGHT_SRC not set (no moonlight-qt checkout)")
class PatchAppliesTest(unittest.TestCase):
    def test_series_applies_to_the_source(self):
        source = os.environ["MOONLIGHT_SRC"]
        self.assertTrue(shutil.which("patch"), "patch is not installed")
        for name in series():
            with open(os.path.join(PATCHES, name), "rb") as patch:
                result = subprocess.run(["patch", "-p1", "--dry-run", "--forward", "-d", source],
                                        stdin=patch, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
