#!/usr/bin/env python3
"""Local test of ansible/roles/power/files/pad-sleep. Run by scripts/validate.sh.

    python3 ansible/tests/test-pad-sleep.py

The helper runs under bash with its paths pointed into a temporary directory (the MOONLIGHTOS_*
variables) and stub systemctl, pgrep, journalctl and loginctl first on PATH, which a test controls
through flag files. The "pad" is a fake USB device directory. The suspend stub plugs the pad back
in, so a run that suspends ends on its own ("Controller is back").
"""

import os
import subprocess
import tempfile
import threading
import time
import unittest

HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "roles", "power", "files",
                      "pad-sleep")
VENDOR, PRODUCT = "3537", "1040"


class PadSleepTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name
        self.bin = self.path("bin")
        os.makedirs(self.bin)
        os.makedirs(self.path("usb"))
        self.calls = self.path("calls")
        self.write("moonlightos.conf", "MOONLIGHTOS_USER=moonlight\n"
                                       "MOONLIGHTOS_SERVICE=moonlight-kiosk.service\n")
        self.write("power.conf", f"PAD_USB_VENDOR={VENDOR}\nPAD_USB_PRODUCT={PRODUCT}\n"
                                 "GRACE=2\nPOLL=1\n")
        flag = self.path
        self.stub("systemctl", f"""plug_in() {{
    mkdir -p '{flag("usb", "1-1")}'
    echo {VENDOR} > '{flag("usb", "1-1", "idVendor")}'
    echo {PRODUCT} > '{flag("usb", "1-1", "idProduct")}'
}}
echo "systemctl $*" >> '{self.calls}'
case "$1" in
    try-restart) [ -e '{flag("stuck")}' ] || rm -f '{flag("stream")}'
                 [ -e '{flag("pad-back-on-restart")}' ] && plug_in
                 [ -e '{flag("ssh-on-restart")}' ] && : > '{flag("ssh")}'
                 exit 0 ;;
    suspend) plug_in; exit 0 ;;
esac
exit 1""")
        self.stub("pgrep", f"""[ -e '{flag("moonlight")}' ] || exit 1
echo 4242""")
        self.stub("journalctl", f"""if [ -e '{flag("stream")}' ]; then
    echo 'Global video stats'; echo 'Starting video stream'
else
    echo 'Starting video stream'; echo 'Global video stats'
fi""")
        self.stub("loginctl", f"""case "$1" in
    list-sessions) [ -e '{flag("ssh")}' ] && echo '7 1000 admin -'; exit 0 ;;
    show-session) case "$3" in Remote) echo yes ;; State) echo active ;; esac; exit 0 ;;
esac
exit 1""")
        self.flag("moonlight")  # the menu is up: Moonlight runs, no stream

    def path(self, *parts):
        return os.path.join(self.dir, *parts)

    def write(self, name, text):
        with open(self.path(name), "w", encoding="ascii") as out:
            out.write(text)

    def stub(self, name, body):
        path = os.path.join(self.bin, name)
        with open(path, "w", encoding="ascii") as out:
            out.write("#!/bin/sh\n" + body + "\n")
        os.chmod(path, 0o755)

    def flag(self, name):
        open(self.path(name), "w", encoding="ascii").close()

    def request(self, age=1):
        self.write("pad-off-request", f"{int(time.time()) - age}\n")

    def run_helper(self, seconds):
        """Run pad-sleep for at most `seconds`; returns (output, elapsed, ended by itself)."""
        env = dict(os.environ,
                   PATH=self.bin + os.pathsep + os.environ["PATH"],
                   MOONLIGHTOS_CONF=self.path("moonlightos.conf"),
                   MOONLIGHTOS_POWER_CONF=self.path("power.conf"),
                   MOONLIGHTOS_PAD_REQUEST=self.path("pad-off-request"),
                   MOONLIGHTOS_USB_DEVICES=self.path("usb"),
                   MOONLIGHTOS_MAINTENANCE_FILE=self.path("maintenance"),
                   MOONLIGHTOS_END_STREAM_WAIT="2")
        started = time.monotonic()
        proc = subprocess.Popen(["bash", HELPER], env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        try:
            output, _ = proc.communicate(timeout=seconds)
            ended = True
        except subprocess.TimeoutExpired:
            proc.kill()
            output, _ = proc.communicate()
            ended = False
        return output, time.monotonic() - started, ended

    def systemctl_calls(self):
        if not os.path.exists(self.calls):
            return []
        with open(self.calls, encoding="ascii") as calls:
            return calls.read().splitlines()

    # --- Home-button request ------------------------------------------------------------------
    def test_request_in_the_menu_suspends_at_once(self):
        self.request()
        output, elapsed, ended = self.run_helper(10)
        self.assertTrue(ended, output)
        self.assertEqual(self.systemctl_calls(), ["systemctl suspend"])
        self.assertIn("Suspending on the Home-button request.", output)
        self.assertNotIn("Ending the stream", output)
        self.assertLess(elapsed, 4)
        self.assertFalse(os.path.exists(self.path("pad-off-request")))

    def test_request_during_a_stream_ends_it_then_suspends(self):
        self.flag("stream")
        self.request()
        output, elapsed, ended = self.run_helper(10)
        self.assertTrue(ended, output)
        self.assertEqual(self.systemctl_calls(),
                         ["systemctl try-restart moonlight-kiosk.service", "systemctl suspend"])
        self.assertIn("Ending the stream for the Home-button request", output)
        self.assertIn("The stream has ended", output)
        self.assertIn("Suspending on the Home-button request.", output)
        self.assertNotIn("Not counting: a stream is running", output)
        self.assertLess(elapsed, 4)

    def test_stream_that_does_not_end_keeps_the_client_awake(self):
        self.flag("stream")
        self.flag("stuck")
        self.request()
        output, _, ended = self.run_helper(7)
        self.assertFalse(ended, output)
        self.assertEqual(self.systemctl_calls(), ["systemctl try-restart moonlight-kiosk.service"])
        self.assertIn("A stream is still running after the restart; not suspending", output)
        self.assertIn("Not counting: a stream is running.", output)

    def test_console_mode_suspends_without_touching_the_kiosk(self):
        # The suspend's moonlightos-console-sleep.service ends the stream instead.
        self.write("moonlightos.conf", "MOONLIGHTOS_USER=moonlight\n"
                                       "MOONLIGHTOS_SERVICE=moonlight-kiosk.service\n"
                                       "MOONLIGHTOS_CONSOLE=1\n")
        self.flag("stream")
        self.request()
        output, elapsed, ended = self.run_helper(10)
        self.assertTrue(ended, output)
        self.assertEqual(self.systemctl_calls(), ["systemctl suspend"])
        self.assertNotIn("Ending the stream", output)
        self.assertLess(elapsed, 4)

    def test_pad_back_while_the_stream_ends(self):
        self.flag("stream")
        self.flag("pad-back-on-restart")
        self.request()
        output, _, ended = self.run_helper(10)
        self.assertTrue(ended, output)
        self.assertEqual(self.systemctl_calls(), ["systemctl try-restart moonlight-kiosk.service"])
        self.assertIn("Controller is back; not suspending.", output)

    def test_ssh_login_while_the_stream_ends(self):
        self.flag("stream")
        self.flag("ssh-on-restart")
        self.request()
        output, _, ended = self.run_helper(5)
        self.assertFalse(ended, output)
        self.assertEqual(self.systemctl_calls(), ["systemctl try-restart moonlight-kiosk.service"])
        self.assertIn("Not counting: someone is logged in over SSH.", output)

    def test_request_in_maintenance_mode(self):
        self.flag("stream")
        self.flag("maintenance")
        self.request()
        output, _, ended = self.run_helper(4)
        self.assertFalse(ended, output)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn("Not counting: maintenance mode is on.", output)

    def test_request_with_an_ssh_session(self):
        self.flag("stream")
        self.flag("ssh")
        self.request()
        output, _, ended = self.run_helper(4)
        self.assertFalse(ended, output)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn("Not counting: someone is logged in over SSH.", output)

    def test_stale_request_uses_the_grace_period(self):
        self.request(age=60)
        output, elapsed, ended = self.run_helper(10)
        self.assertTrue(ended, output)
        self.assertIn("Ignoring a Home-button request from", output)
        self.assertIn("Controller gone for 2 s; suspending.", output)
        self.assertEqual(self.systemctl_calls(), ["systemctl suspend"])
        self.assertGreaterEqual(elapsed, 2)

    # --- no request ---------------------------------------------------------------------------
    def test_pad_off_during_a_stream_without_a_request(self):
        self.flag("stream")
        output, _, ended = self.run_helper(5)
        self.assertFalse(ended, output)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn("Not counting: a stream is running.", output)

    def test_pad_back_during_the_countdown(self):
        self.write("power.conf", f"PAD_USB_VENDOR={VENDOR}\nPAD_USB_PRODUCT={PRODUCT}\n"
                                 "GRACE=30\nPOLL=1\n")
        os.makedirs(self.path("usb", "2-1"))
        with open(self.path("usb", "2-1", "idVendor"), "w", encoding="ascii") as out:
            out.write("1d6b\n")  # another device, not the pad

        def plug_in():
            time.sleep(1.5)
            os.makedirs(self.path("usb", "1-1"))
            for name, value in (("idVendor", VENDOR), ("idProduct", PRODUCT)):
                with open(self.path("usb", "1-1", name), "w", encoding="ascii") as out:
                    out.write(value + "\n")

        thread = threading.Thread(target=plug_in)
        thread.start()
        output, elapsed, ended = self.run_helper(10)
        thread.join()
        self.assertTrue(ended, output)
        self.assertIn("Controller is back; not suspending.", output)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertLess(elapsed, 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
