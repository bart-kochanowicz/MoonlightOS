#!/usr/bin/env python3
"""Local test of ansible/roles/kiosk/files/kiosk-start-app. Run by scripts/validate.sh.

    python3 ansible/tests/test-kiosk-start-app.py

The helper runs as a subprocess against a TCP listener (the "host") and a UDP listener (its
Wake-on-LAN ports) on 127.0.0.1, with stub systemctl, pgrep and journalctl that a test controls
through flag files.
"""

import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "roles", "kiosk", "files",
                      "kiosk-start-app")
MAC = "02:ab:03:00:cd:04"
PACKET = b"\xff" * 6 + bytes.fromhex("02ab0300cd04") * 16


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class StartAppTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name
        os.makedirs(self.path("run", "kiosk"))
        self.marker = self.path("run", "kiosk", "start-app")
        self.calls = self.path("systemctl.calls")
        self.stub("systemctl", f"""echo "$*" >> '{self.calls}'
case "$1" in
    is-active) [ -e '{self.path("kiosk-inactive")}' ] && exit 3; exit 0 ;;
    try-restart) exit 0 ;;
esac
exit 1""")
        self.stub("pgrep", f"""[ -e '{self.path("stream")}' ] || exit 1
echo 4242""")
        # Running stream: the start comes last. With the "ended" flag the stats come last.
        self.stub("journalctl", f"""if [ -e '{self.path("ended")}' ]; then
    echo 'Starting video stream'; echo 'Global video stats'
else
    echo 'Global video stats'; echo 'Starting video stream'
fi""")
        self.proc = self.path("proc")
        self.port = free_port()
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp.bind(("127.0.0.1", 0))
        self.udp.settimeout(0.2)
        self.addCleanup(self.udp.close)

    def path(self, *parts):
        return os.path.join(self.dir, *parts)

    def stub(self, name, body):
        path = self.path(name)
        with open(path, "w", encoding="ascii") as out:
            out.write("#!/bin/sh\n" + body + "\n")
        os.chmod(path, 0o755)

    def flag(self, name):
        open(self.path(name), "w", encoding="ascii").close()

    def host_up(self, delay=0.0):
        """Start listening on the host port, now or after delay seconds."""
        def listen():
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("127.0.0.1", self.port))
            sock.listen(8)
            self.addCleanup(sock.close)
        if delay:
            timer = threading.Timer(delay, listen)
            timer.start()
            self.addCleanup(timer.cancel)
        else:
            listen()

    def run_helper(self, *extra, mac=MAC, wait="10"):
        argv = [sys.executable, HELPER, "--host", "127.0.0.1", "--wait-sec", wait,
                "--marker", self.marker, "--maintenance-file", self.path("maintenance"),
                "--port", str(self.port), "--wol-ports", str(self.udp.getsockname()[1]),
                "--systemctl", self.path("systemctl"), "--pgrep", self.path("pgrep"),
                "--journalctl", self.path("journalctl"), "--proc", self.proc]
        if mac:
            argv += ["--mac", mac]
        started = time.monotonic()
        result = subprocess.run(argv + list(extra), capture_output=True, text=True, timeout=60,
                                check=False)
        result.elapsed = time.monotonic() - started
        return result

    def packets(self):
        received = []
        while True:
            try:
                received.append(self.udp.recv(1024))
            except (TimeoutError, socket.timeout):
                return received

    def restarted(self):
        if not os.path.exists(self.calls):
            return False
        with open(self.calls, encoding="ascii") as calls:
            return "try-restart moonlight-kiosk.service" in calls.read()

    # --- host ---------------------------------------------------------------------------------
    def test_host_answers_at_once(self):
        self.host_up()
        result = self.run_helper()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.exists(self.marker))
        self.assertTrue(self.restarted())
        self.assertLess(result.elapsed, 3)
        self.assertIn("Restarted moonlight-kiosk.service", result.stderr)

    def test_host_answers_after_a_few_seconds(self):
        self.host_up(delay=6)
        result = self.run_helper()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.exists(self.marker))
        self.assertTrue(self.restarted())
        self.assertGreaterEqual(result.elapsed, 5.5)
        packets = self.packets()
        self.assertGreaterEqual(len(packets), 2)  # at 0 s and 5 s
        for packet in packets:
            self.assertEqual(packet, PACKET)

    def test_host_never_answers(self):
        result = self.run_helper(wait="3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(os.path.exists(self.marker))
        self.assertFalse(self.restarted())
        self.assertIn("did not answer", result.stderr)
        self.assertIn("the menu stays", result.stderr)
        self.assertLess(result.elapsed, 6)

    def test_no_mac_no_packets(self):
        self.host_up(delay=1.5)
        result = self.run_helper(mac="")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.exists(self.marker))
        self.assertEqual(self.packets(), [])

    def test_mac_with_dashes(self):
        self.host_up(delay=1.5)
        result = self.run_helper(mac="02-AB-03-00-CD-04")
        self.assertEqual(result.returncode, 0, result.stderr)
        packets = self.packets()
        self.assertGreaterEqual(len(packets), 1)
        self.assertEqual(packets[0], PACKET)
        self.assertEqual(len(packets[0]), 102)

    def test_bad_mac_is_refused(self):
        result = self.run_helper(mac="02:ab:03:00:cd")
        self.assertEqual(result.returncode, 2)

    # --- guards -------------------------------------------------------------------------------
    def test_stream_started_during_the_wait(self):
        self.host_up(delay=3)
        threading.Timer(1, self.flag, args=("stream",)).start()
        result = self.run_helper()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(os.path.exists(self.marker))
        self.assertFalse(self.restarted())
        self.assertIn("Host is up, but not starting the start app: a stream is running", result.stderr)

    def test_stream_already_running(self):
        self.host_up()
        self.flag("stream")
        result = self.run_helper()
        self.assertFalse(os.path.exists(self.marker))
        self.assertIn("Not starting the start app: a stream is running", result.stderr)

    def test_kiosk_not_running(self):
        self.host_up()
        self.flag("kiosk-inactive")
        result = self.run_helper()
        self.assertFalse(os.path.exists(self.marker))
        self.assertFalse(self.restarted())
        self.assertIn("is not running", result.stderr)

    def test_maintenance_mode(self):
        self.host_up()
        self.flag("maintenance")
        result = self.run_helper()
        self.assertFalse(os.path.exists(self.marker))
        self.assertIn("maintenance mode is on", result.stderr)

    def test_kiosk_stopped_during_the_wait(self):
        self.host_up(delay=2)
        threading.Timer(0.5, self.flag, args=("kiosk-inactive",)).start()
        result = self.run_helper()
        self.assertFalse(os.path.exists(self.marker))
        self.assertFalse(self.restarted())

    def moonlight_process(self, *argv):
        """The kiosk's Moonlight (pid 4242 from the pgrep stub) with this command line."""
        os.makedirs(os.path.join(self.proc, "4242"), exist_ok=True)
        with open(os.path.join(self.proc, "4242", "cmdline"), "wb") as out:
            out.write(b"\0".join(a.encode() for a in ("/usr/bin/moonlight-qt",) + argv) + b"\0")
        self.flag("stream")  # pgrep now finds it

    def restarts(self):
        if not os.path.exists(self.calls):
            return 0
        with open(self.calls, encoding="ascii") as calls:
            return calls.read().count("try-restart moonlight-kiosk.service")

    def test_stale_start_app_dialog_goes_to_the_menu_first(self):
        # The last start app stream ended (connection lost) and Moonlight waits on its dialog.
        self.moonlight_process("stream", "192.0.2.10", "Steam Big Picture")
        self.flag("ended")
        result = self.run_helper(wait="2")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.restarts(), 1)  # to the menu, then the host never answered
        self.assertFalse(os.path.exists(self.marker))
        self.assertIn("restarted it to the menu", result.stderr)
        self.assertIn("the menu stays", result.stderr)

    def test_stale_start_app_then_host_answers(self):
        self.moonlight_process("stream", "192.0.2.10", "Steam Big Picture")
        self.flag("ended")
        self.host_up(delay=1.5)
        result = self.run_helper()
        self.assertEqual(self.restarts(), 2)  # menu first, then the start app
        self.assertTrue(os.path.exists(self.marker))

    def test_menu_is_left_alone(self):
        self.moonlight_process()  # the menu: no arguments
        self.flag("ended")
        result = self.run_helper(wait="2")
        self.assertEqual(self.restarts(), 0)
        self.assertNotIn("restarted it to the menu", result.stderr)

    def test_live_start_app_stream_is_left_alone(self):
        self.moonlight_process("stream", "192.0.2.10", "Steam Big Picture")
        self.host_up()
        result = self.run_helper()
        self.assertEqual(self.restarts(), 0)
        self.assertIn("a stream is running", result.stderr)

    def test_marker_directory_missing(self):
        self.host_up()
        os.rmdir(self.path("run", "kiosk"))
        result = self.run_helper()
        self.assertFalse(self.restarted())
        self.assertIn("is missing", result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
