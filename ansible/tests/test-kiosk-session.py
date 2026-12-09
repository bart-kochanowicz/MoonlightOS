#!/usr/bin/env python3
"""Local dry run of ansible/roles/kiosk/files/kiosk-session. Run by scripts/validate.sh.

    python3 ansible/tests/test-kiosk-session.py

Runs the launcher with bash and stubs for moonlight-qt and cage on override variables, for both
session types. In console mode the mode file says "stream" or "menu"; the moonlight-qt stub prints
what Moonlight 6.2.0 prints for each way a CLI stream ends:
  quit         "Starting video stream", then exit 0 (Start+Select+LB+RB: no termination callback);
  host-ended   "Starting video stream", "Connection terminated: 0", exit 0 (the app quit on the host);
  lost         "Starting video stream", "Connection terminated: -1", exit 0 after the dialog;
  no-app       no stream at all, exit 0 after the error dialog (app not found);
  crash        exit 134.
"""

import os
import subprocess
import tempfile
import unittest

SESSION = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "roles", "kiosk", "files",
                       "kiosk-session")
ENDINGS = {
    "quit": "echo 'Starting video stream'; echo 'Global video stats'; exit 0",
    "host-ended": "echo 'Starting video stream'; echo 'Connection terminated: 0'; exit 0",
    "lost": "echo 'Starting video stream'; echo 'Connection terminated: -1' >&2; exit 0",
    "no-app": "echo 'qml: Failed to find app'; exit 0",
    "crash": "echo 'Starting video stream'; exit 134",
}


class KioskSessionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.calls = self.path("calls")
        os.makedirs(self.path("run"))
        os.makedirs(self.path("xdg"))
        # Each stub logs one line: its name and arguments. A stream plays $STUB_ENDING.
        self.stub("moonlight-qt", f"""echo "moonlight $*" >> '{self.calls}'
if [ "$1" = stream ]; then
    case "$STUB_ENDING" in
{''.join(f"        {name}) {body} ;;{chr(10)}" for name, body in ENDINGS.items())}    esac
fi
exit 0""")
        self.stub("cage", f"""echo "cage $*" >> '{self.calls}'
while [ "$#" -gt 0 ] && [ "$1" != "--" ]; do shift; done
shift
exec "$@" """)

    def path(self, *parts):
        return os.path.join(self.tmp.name, *parts)

    def stub(self, name, body):
        with open(self.path(name), "w", encoding="ascii") as out:
            out.write("#!/bin/sh\n" + body + "\n")
        os.chmod(self.path(name), 0o755)

    def read(self, name):
        try:
            with open(self.path("run", name), encoding="ascii") as source:
                return source.read().strip()
        except OSError:
            return ""

    def run_session(self, *args, session="kms", mode=None, ending="quit", console="1",
                    host="192.0.2.10", app="Steam Big Picture"):
        if os.path.exists(self.calls):
            os.remove(self.calls)
        for name in ("mode", "outcome"):
            if os.path.exists(self.path("run", name)):
                os.remove(self.path("run", name))
        if mode:
            with open(self.path("run", "mode"), "w", encoding="ascii") as out:
                out.write(mode + "\n")
        env = {
            "PATH": os.environ["PATH"],
            "MOONLIGHTOS_SESSION": session,
            "MOONLIGHTOS_CAGE_ARGS": "-s",
            "MOONLIGHTOS_CONSOLE": console,
            "MOONLIGHTOS_START_HOST": host,
            "MOONLIGHTOS_START_APP": app,
            "MOONLIGHTOS_MOONLIGHT_BIN": self.path("moonlight-qt"),
            "MOONLIGHTOS_CAGE_BIN": self.path("cage"),
            "MOONLIGHTOS_KIOSK_RUN_DIR": self.path("run"),
            "XDG_RUNTIME_DIR": self.path("xdg"),
            "STUB_ENDING": ending,
        }
        result = subprocess.run(["bash", SESSION, *args], capture_output=True, text=True, env=env,
                                timeout=20, check=False)
        calls = []
        if os.path.exists(self.calls):
            with open(self.calls, encoding="ascii") as log:
                calls = log.read().splitlines()
        return result, calls

    def test_menu_without_a_mode_file(self):
        for session in ("kms", "cage"):
            with self.subTest(session=session):
                result, calls = self.run_session(session=session)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(calls[-1], "moonlight ")
                self.assertNotIn("stream", " ".join(calls))
                self.assertIn("moonlightos: menu", result.stderr)

    def test_menu_mode(self):
        result, calls = self.run_session(mode="menu")
        self.assertEqual(calls, ["moonlight "])
        self.assertEqual(self.read("outcome"), "")

    def test_quit_from_the_controller_becomes_the_menu(self):
        for session in ("kms", "cage"):
            with self.subTest(session=session):
                result, calls = self.run_session(session=session, mode="stream", ending="quit")
                self.assertEqual(result.returncode, 0, result.stderr)
                moonlight = [call for call in calls if call.startswith("moonlight")]
                self.assertEqual(moonlight, ["moonlight stream 192.0.2.10 Steam Big Picture", "moonlight "])
                self.assertEqual(self.read("outcome"), "quit")
                self.assertEqual(self.read("mode"), "menu")
                if session == "cage":
                    self.assertEqual(calls[0], "cage -s -- " + SESSION + " --moonlightos-stream-client")

    def test_endings_reported_to_the_supervisor(self):
        expected = {"host-ended": "host-ended", "lost": "error", "no-app": "error", "crash": "error"}
        for ending, outcome in expected.items():
            with self.subTest(ending=ending):
                result, calls = self.run_session(mode="stream", ending=ending)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(calls, ["moonlight stream 192.0.2.10 Steam Big Picture"])
                self.assertEqual(self.read("outcome"), outcome)
                self.assertEqual(self.read("mode"), "stream")
                self.assertIn(f"outcome {outcome}", result.stderr)

    def test_stream_output_still_reaches_the_journal(self):
        result, _ = self.run_session(mode="stream", ending="host-ended")
        self.assertIn("Connection terminated: 0", result.stdout + result.stderr)

    def test_no_stream_outside_console_mode(self):
        for kwargs in ({"console": "0"}, {"host": ""}, {"app": ""}):
            with self.subTest(**kwargs):
                _, calls = self.run_session(mode="stream", **kwargs)
                self.assertEqual(calls, ["moonlight "])

    def test_arguments_are_passed_through(self):
        _, calls = self.run_session("pair", "192.0.2.10", mode="stream")
        self.assertEqual(calls, ["moonlight pair 192.0.2.10"])

    def test_unknown_session(self):
        result, calls = self.run_session(session="x11")
        self.assertEqual(result.returncode, 64)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
