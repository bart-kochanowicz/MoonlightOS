#!/usr/bin/env python3
"""Local test of the boot role's splash helper and Plymouth theme. Run by scripts/validate.sh.

    python3 ansible/tests/test-moonlightos-splash.py

moonlightos-splash runs under sh with stub plymouth, plymouthd and plymouth-handoff-wait (the
MOONLIGHTOS_* variables) that log their arguments; a flag file decides whether Plymouth "runs".
The theme checks are static: Plymouth itself is not on a workstation.
"""

import os
import re
import struct
import subprocess
import tempfile
import unittest
import zlib

BOOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "roles", "boot", "files")
HELPER = os.path.join(BOOT, "moonlightos-splash")
THEME = os.path.join(BOOT, "plymouth", "moonlightos")


class SplashHelperTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.calls = self.path("calls")
        running = self.path("running")
        self.stub("plymouth", f"""echo "plymouth $*" >> '{self.calls}'
[ "$1" = --ping ] && {{ [ -e '{running}' ]; exit; }}
exit 0""")
        self.stub("plymouthd", f"""echo "plymouthd $*" >> '{self.calls}'
: > '{running}'""")
        self.stub("handoff-wait", f"""echo "handoff-wait $*" >> '{self.calls}'""")

    def path(self, *parts):
        return os.path.join(self.tmp.name, *parts)

    def stub(self, name, body):
        with open(self.path(name), "w", encoding="ascii") as out:
            out.write("#!/bin/sh\n" + body + "\n")
        os.chmod(self.path(name), 0o755)

    def run_helper(self, *args, running=False):
        if running:
            open(self.path("running"), "w", encoding="ascii").close()
        env = dict(os.environ, MOONLIGHTOS_PLYMOUTH=self.path("plymouth"),
                   MOONLIGHTOS_PLYMOUTHD=self.path("plymouthd"),
                   MOONLIGHTOS_HANDOFF_WAIT=self.path("handoff-wait"))
        result = subprocess.run(["sh", HELPER, *args], env=env, capture_output=True, text=True,
                                timeout=30, check=False)
        calls = []
        if os.path.exists(self.calls):
            with open(self.calls, encoding="ascii") as log:
                calls = [line for line in log.read().splitlines() if line != "plymouth --ping"]
        return result, calls

    def test_show_starts_plymouth_when_it_is_not_running(self):
        result, calls = self.run_helper("show")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, ["plymouthd --mode=boot --attach-to-session --pid-file=/run/plymouth/pid",
                                 "plymouth show-splash"])

    def test_show_reuses_a_running_plymouth(self):
        result, calls = self.run_helper("show", running=True)
        self.assertEqual(calls, ["plymouth show-splash"])

    def test_message_and_clear(self):
        _, calls = self.run_helper("message", "The PC is not answering.", running=True)
        self.assertEqual(calls, ["plymouth display-message --text=The PC is not answering."])
        os.remove(self.calls)
        _, calls = self.run_helper("message", running=True)
        self.assertEqual(calls, ["plymouth hide-message --text="])

    def test_handoff_waits_then_keeps_the_last_frame(self):
        _, calls = self.run_helper("handoff", "moonlight-kiosk.service", running=True)
        self.assertEqual(calls, ["handoff-wait moonlight-kiosk.service", "plymouth quit --retain-splash"])

    def test_deactivate_and_quit(self):
        _, calls = self.run_helper("deactivate", running=True)
        self.assertEqual(calls, ["plymouth deactivate"])
        os.remove(self.calls)
        _, calls = self.run_helper("quit", running=True)
        self.assertEqual(calls, ["plymouth quit"])

    def test_nothing_to_do_without_plymouth(self):
        for args in (("message", "x"), ("deactivate",), ("handoff",), ("quit",)):
            result, calls = self.run_helper(*args)
            self.assertEqual(result.returncode, 0, args)
            self.assertEqual(calls, [], args)

    def test_unknown_command(self):
        result, _ = self.run_helper("blink")
        self.assertEqual(result.returncode, 64)


class ThemeTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(THEME, "moonlightos.script"), encoding="utf-8") as script:
            self.script = script.read()
        self.code = "\n".join(line.split("#", 1)[0] for line in self.script.splitlines())

    def test_braces_and_parentheses_balance(self):
        for opening, closing in ("{}", "()"):
            self.assertEqual(self.code.count(opening), self.code.count(closing), opening + closing)

    def test_callbacks_are_set(self):
        for call in ("SetRefreshFunction(refresh_callback)",
                     "SetDisplayMessageFunction(message_callback)",
                     "SetHideMessageFunction(hide_message_callback)"):
            self.assertIn(f"Plymouth.{call}", self.code)

    def test_message_sprite_outlives_its_callback(self):
        # A callback's locals are freed when it returns; a local sprite would vanish at once.
        body = re.search(r"fun message_callback \(text\) \{(.*?)\n\}", self.code, re.S).group(1)
        for line in body.strip().splitlines():
            self.assertTrue(line.strip().startswith("global."), line)

    def test_only_images_from_the_theme(self):
        self.assertEqual(sorted(set(re.findall(r'Image\("([^"]+)"\)', self.code))), ["dot.png", "logo.png"])

    def test_dot_is_a_64px_rgba_png(self):
        with open(os.path.join(THEME, "dot.png"), "rb") as png:
            data = png.read()
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height, depth, colour = struct.unpack(">IIBB", data[16:26])
        self.assertEqual((width, height, depth, colour), (64, 64, 8, 6))
        self.assertEqual(zlib.crc32(data[12:29]) & 0xFFFFFFFF, struct.unpack(">I", data[29:33])[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
