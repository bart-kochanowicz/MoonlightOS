#!/usr/bin/env python3
"""Local dry run of ansible/roles/kiosk/files/kiosk-session. Run by scripts/validate.sh.

    python3 ansible/tests/test-kiosk-session.py

Runs the launcher with bash and stubs for moonlight-qt and cage on override variables, for both
session types: no marker, marker, marker with an empty host, a stale marker, and arguments (pair).
"""

import os
import subprocess
import tempfile
import time
import unittest

SESSION = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "roles", "kiosk", "files",
                       "kiosk-session")


class KioskSessionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.calls = self.path("calls")
        self.marker = self.path("start-app")
        # Each stub logs one line: its name and arguments. moonlight-qt exits with $STUB_STATUS.
        self.stub("moonlight-qt", f"""echo "moonlight $*" >> '{self.calls}'
exit "${{STUB_STATUS:-0}}" """)
        self.stub("cage", f"""echo "cage $*" >> '{self.calls}'
while [ "$#" -gt 0 ] && [ "$1" != "--" ]; do shift; done
shift
exec "$@" """)

    def path(self, name):
        return os.path.join(self.tmp.name, name)

    def stub(self, name, body):
        with open(self.path(name), "w", encoding="ascii") as out:
            out.write("#!/bin/sh\n" + body + "\n")
        os.chmod(self.path(name), 0o755)

    def make_marker(self, age=0):
        with open(self.marker, "w", encoding="ascii") as out:
            out.write("0\n")
        if age:
            past = time.time() - age
            os.utime(self.marker, (past, past))

    def run_session(self, *args, session="kms", host="192.0.2.10", app="Steam Big Picture", status=0):
        env = {
            "PATH": os.environ["PATH"],
            "MOONLIGHTOS_SESSION": session,
            "MOONLIGHTOS_CAGE_ARGS": "-s",
            "MOONLIGHTOS_START_HOST": host,
            "MOONLIGHTOS_START_APP": app,
            "MOONLIGHTOS_MOONLIGHT_BIN": self.path("moonlight-qt"),
            "MOONLIGHTOS_CAGE_BIN": self.path("cage"),
            "MOONLIGHTOS_START_MARKER": self.marker,
            "STUB_STATUS": str(status),
        }
        result = subprocess.run(["bash", SESSION, *args], capture_output=True, text=True, env=env,
                                timeout=20, check=False)
        calls = []
        if os.path.exists(self.calls):
            with open(self.calls, encoding="ascii") as log:
                calls = log.read().splitlines()
        return result, calls

    def test_no_marker(self):
        for session in ("kms", "cage"):
            with self.subTest(session=session):
                os.path.exists(self.calls) and os.remove(self.calls)
                result, calls = self.run_session(session=session)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(calls[-1], "moonlight ")
                self.assertNotIn("stream", " ".join(calls))
                self.assertIn("moonlightos: menu", result.stderr)

    def test_marker_kms(self):
        self.make_marker()
        result, calls = self.run_session()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(calls, ["moonlight stream 192.0.2.10 Steam Big Picture", "moonlight "])
        self.assertFalse(os.path.exists(self.marker))
        self.assertIn("start app: streaming 'Steam Big Picture' from 192.0.2.10", result.stderr)

    def test_marker_cage_one_compositor(self):
        self.make_marker()
        result, calls = self.run_session(session="cage")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len([c for c in calls if c.startswith("cage ")]), 1)
        self.assertTrue(calls[0].startswith("cage -s -- "))
        self.assertTrue(calls[0].endswith(" --moonlightos-start-app-client"))
        self.assertEqual(calls[1:], ["moonlight stream 192.0.2.10 Steam Big Picture", "moonlight "])
        self.assertFalse(os.path.exists(self.marker))

    def test_menu_after_failed_stream(self):
        self.make_marker()
        result, calls = self.run_session(status=1)
        self.assertEqual(calls, ["moonlight stream 192.0.2.10 Steam Big Picture", "moonlight "])
        self.assertIn("stream ended (exit 1)", result.stderr)

    def test_marker_with_empty_host(self):
        self.make_marker()
        result, calls = self.run_session(host="")
        self.assertEqual(calls, ["moonlight "])
        self.assertTrue(os.path.exists(self.marker))  # ignored, not consumed

    def test_stale_marker(self):
        self.make_marker(age=600)
        result, calls = self.run_session()
        self.assertEqual(calls, ["moonlight "])
        self.assertFalse(os.path.exists(self.marker))
        self.assertIn("stale marker", result.stderr)

    def test_arguments_pass_through(self):
        for session in ("kms", "cage"):
            with self.subTest(session=session):
                os.path.exists(self.calls) and os.remove(self.calls)
                self.make_marker()
                result, calls = self.run_session("pair", "192.0.2.10", "--pin", "1234", session=session)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(calls[-1], "moonlight pair 192.0.2.10 --pin 1234")
                if session == "cage":
                    self.assertEqual(calls[0], f"cage -s -- {self.path('moonlight-qt')} pair 192.0.2.10 --pin 1234")
                self.assertTrue(os.path.exists(self.marker))  # pairing leaves the marker alone

    def test_crash_restart_shows_the_menu(self):
        self.make_marker()
        self.run_session(status=139)
        os.remove(self.calls)
        result, calls = self.run_session()  # the unit's restart
        self.assertEqual(calls, ["moonlight "])

    def test_unknown_session(self):
        result, _ = self.run_session(session="x11")
        self.assertEqual(result.returncode, 64)


if __name__ == "__main__":
    unittest.main(verbosity=2)
