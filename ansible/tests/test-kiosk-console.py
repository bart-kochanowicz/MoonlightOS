#!/usr/bin/env python3
"""Local test of ansible/roles/kiosk/files/kiosk-console. Run by scripts/validate.sh.

    python3 ansible/tests/test-kiosk-console.py

The supervisor runs as a subprocess against:
- stub systemctl and moonlightos-splash that log their calls; the systemctl stub plays the kiosk
  unit: each "start" takes the next line of a behaviour file ("host-ended 0.3" ends the stream with
  that outcome after 0.3 s, "quit-to-menu", "error", "crash" (the unit ends up failed, as a crash
  does with Restart=no), "fail" (refused: start limit hit), "stay");
- a TCP listener on 127.0.0.1 as the host and a UDP socket for its Wake-on-LAN ports;
- a fake input device: a sysfs-like directory with the pad's ids and a regular file that the test
  appends struct input_event records to.
"""

import os
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "roles", "kiosk", "files",
                      "kiosk-console")
MAC = "02:ab:03:00:cd:04"
EVENT = struct.Struct("@llHHi")
COMBO = (0x13A, 0x13B, 0x136, 0x137)
MESSAGE = "The PC is not answering. Press Start+Select+LB+RB for the menu."


class ConsoleTest(unittest.TestCase):
    def setUp(self):
        # The systemctl stub's background jobs may still write a file while the directory goes.
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.tmp.cleanup)
        for name in ("run", "sys/event3/device/id", "dev"):
            os.makedirs(self.path(name))
        self.calls = self.path("calls")
        self.state = self.path("kiosk-state")
        self.behaviours = self.path("behaviours")
        with open(self.state, "w", encoding="ascii") as out:
            out.write("inactive\n")
        run = self.path("run")
        self.stub("systemctl", f"""echo "systemctl $*" >> '{self.calls}'
state='{self.state}'
result='{self.state}.result'
case "$1" in
    show) cat "$result" 2>/dev/null || echo success; exit 0 ;;
    is-active) s="$(cat "$state")"; echo "$s"; [ "$s" = active ]; exit ;;
    stop) [ "$2" = moonlight-kiosk.service ] && echo inactive > "$state"; exit 0 ;;
    start)
        [ "$2" = moonlight-kiosk.service ] || exit 0
        line="$(head -n 1 '{self.behaviours}' 2>/dev/null)"
        [ -n "$line" ] && sed -i.bak 1d '{self.behaviours}'
        set -- $line
        case "${{1:-stay}}" in
            fail) echo failed > "$state"; echo start-limit-hit > "$result"; exit 1 ;;
            stay) echo active > "$state" ;;
            quit-to-menu) echo active > "$state"
                (sleep "$2"; echo menu > '{run}/mode.tmp'; mv '{run}/mode.tmp' '{run}/mode') & ;;
            crash) echo active > "$state"
                (sleep "$2"; echo exit-code > "$result"; echo failed > "$state") & ;;
            *) echo active > "$state"
               (sleep "$2"; echo "$1" > '{run}/outcome'; echo inactive > "$state") & ;;
        esac
        exit 0 ;;
esac
exit 0""")
        self.stub("splash", f"""echo "splash $*" >> '{self.calls}'""")
        with open(self.path("sys/event3/device/id/vendor"), "w", encoding="ascii") as out:
            out.write("3537\n")
        with open(self.path("sys/event3/device/id/product"), "w", encoding="ascii") as out:
            out.write("1040\n")
        open(self.path("dev/event3"), "wb").close()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp.bind(("127.0.0.1", 0))
        self.udp.settimeout(0.2)
        self.addCleanup(self.udp.close)

    def path(self, *parts):
        return os.path.join(self.tmp.name, *parts)

    def stub(self, name, body):
        with open(self.path(name), "w", encoding="ascii") as out:
            out.write("#!/bin/sh\n" + body + "\n")
        os.chmod(self.path(name), 0o755)

    def behave(self, *lines):
        with open(self.behaviours, "w", encoding="ascii") as out:
            out.write("".join(line + "\n" for line in lines))

    def host_up(self, delay=0.0):
        def listen():
            sock = socket.socket()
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

    def press_combo(self, delay):
        def press():
            with open(self.path("dev/event3"), "ab") as dev:
                for code in COMBO:
                    dev.write(EVENT.pack(0, 0, 1, code, 1))
        timer = threading.Timer(delay, press)
        timer.start()
        self.addCleanup(timer.cancel)

    def start(self, *extra, command="run", mac=None, wait="30"):
        argv = [sys.executable, HELPER, command, "--kiosk-unit", "moonlight-kiosk.service",
                "--run-dir", self.path("run"), "--maintenance-file", self.path("maintenance"),
                "--splash", self.path("splash"), "--systemctl", self.path("systemctl"),
                "--cursor-param", self.path("cursor")]
        if command == "run":
            argv += ["--host", "127.0.0.1", "--wait-sec", wait, "--port", str(self.port),
                     "--wol-ports", str(self.udp.getsockname()[1]), "--probe-interval", "0.25",
                     "--restart-sec", "0.2", "--pad", "3537:1040",
                     "--sys-input-dir", self.path("sys"), "--dev-input-dir", self.path("dev")]
            if mac:
                argv += ["--mac", mac]
        proc = subprocess.Popen(argv + list(extra), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True)
        self.addCleanup(lambda: proc.poll() is None and proc.kill())
        return proc

    def calls_list(self):
        if not os.path.exists(self.calls):
            return []
        with open(self.calls, encoding="ascii") as log:
            return [line for line in log.read().splitlines() if "is-active" not in line]

    def starts(self):
        return [line for line in self.calls_list() if line == "systemctl start moonlight-kiosk.service"]

    def mode(self):
        try:
            with open(self.path("run", "mode"), encoding="ascii") as mode:
                return mode.read().strip()
        except OSError:
            return ""

    def wait_for(self, condition, timeout=10):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if condition():
                return True
            time.sleep(0.05)
        return False

    def stop(self, proc):
        if proc.poll() is None:
            proc.kill()
        return proc.communicate()[0]

    # --- loading and stream -------------------------------------------------------------------
    def test_boot_streams_once_the_host_answers(self):
        self.host_up()
        proc = self.start()
        handoff = "splash handoff moonlight-kiosk.service"
        self.assertTrue(self.wait_for(lambda: handoff in self.calls_list()), self.calls_list())
        output = self.stop(proc)
        calls = self.calls_list()
        self.assertEqual(self.mode(), "stream")
        self.assertLess(calls.index("splash show"), calls.index("systemctl start moonlight-kiosk.service"))
        self.assertLess(calls.index("splash deactivate"), calls.index("systemctl start moonlight-kiosk.service"))
        self.assertIn("splash handoff moonlight-kiosk.service", calls)
        self.assertIn("answers after", output)

    def cursor(self):
        with open(self.path("cursor"), encoding="ascii") as param:
            return param.read().strip()

    def test_text_cursor_hidden_when_the_console_starts(self):
        with open(self.path("cursor"), "w", encoding="ascii") as out:
            out.write("1\n")
        self.host_up()
        proc = self.start()
        self.assertTrue(self.wait_for(lambda: self.cursor() == "0"))
        self.stop(proc)

    def test_text_cursor_hidden_before_a_suspend(self):
        with open(self.path("cursor"), "w", encoding="ascii") as out:
            out.write("1\n")
        self.assertEqual(self.start(command="sleep").wait(timeout=10), 0)
        self.assertEqual(self.cursor(), "0")

    def test_message_after_the_wait_then_late_host(self):
        self.host_up(delay=2.5)
        proc = self.start(wait="1", mac=MAC)
        self.assertTrue(self.wait_for(lambda: self.starts()), self.calls_list())
        output = self.stop(proc)
        calls = self.calls_list()
        self.assertIn(f"splash message {MESSAGE}", calls)
        self.assertLess(calls.index(f"splash message {MESSAGE}"), calls.index("systemctl start moonlight-kiosk.service"))
        self.assertIn("did not answer within 1 s", output)
        packets = []
        while True:
            try:
                packets.append(self.udp.recv(200))
            except (TimeoutError, socket.timeout):
                break
        self.assertTrue(packets)
        self.assertEqual(packets[0], b"\xff" * 6 + bytes.fromhex("02ab0300cd04") * 16)

    def test_combo_on_the_loading_screen_opens_the_menu(self):
        self.press_combo(0.8)
        proc = self.start()
        self.assertTrue(self.wait_for(lambda: self.starts()), self.calls_list())
        output = self.stop(proc)
        self.assertEqual(self.mode(), "menu")
        self.assertIn("Menu combo pressed", output)

    def test_quit_from_the_controller_keeps_the_menu(self):
        self.host_up()
        self.behave("quit-to-menu 0.3")
        proc = self.start()
        self.assertTrue(self.wait_for(lambda: "quit from the controller" in "".join(self.calls_list()) or self.mode() == "menu"))
        time.sleep(2.5)
        output = self.stop(proc)
        self.assertEqual(len(self.starts()), 1, output)
        self.assertIn("The stream was quit from the controller", output)

    def test_app_ended_on_the_host_once_then_twice(self):
        self.host_up()
        self.behave("host-ended 0.3", "host-ended 0.3", "stay")
        proc = self.start()
        self.assertTrue(self.wait_for(lambda: len(self.starts()) == 3, timeout=15), self.calls_list())
        time.sleep(0.5)
        output = self.stop(proc)
        self.assertEqual(self.mode(), "menu")
        self.assertIn("starting it again", output)
        self.assertIn("again within 2 minutes; opening the menu", output)

    def test_two_errors_open_the_menu(self):
        self.host_up()
        self.behave("error 0.3", "error 0.3", "stay")
        proc = self.start()
        self.assertTrue(self.wait_for(lambda: len(self.starts()) == 3, timeout=15), self.calls_list())
        time.sleep(0.5)
        output = self.stop(proc)
        self.assertEqual(self.mode(), "menu")
        self.assertIn("trying once more", output)
        self.assertIn("failed twice in a row", output)

    def test_crash_counts_as_an_error(self):
        self.host_up()
        self.behave("crash 0.3", "stay")
        proc = self.start()
        self.assertTrue(self.wait_for(lambda: len(self.starts()) == 2, timeout=15), self.calls_list())
        output = self.stop(proc)
        self.assertEqual(self.mode(), "stream")
        self.assertIn("trying once more", output)

    # --- menu ----------------------------------------------------------------------------------
    def test_menu_without_start_on_boot_comes_back_after_exit(self):
        self.behave("crash 0.3", "stay")
        proc = self.start("--no-start-on-boot")
        self.assertTrue(self.wait_for(lambda: len(self.starts()) == 2, timeout=10), self.calls_list())
        self.stop(proc)
        self.assertEqual(self.mode(), "menu")
        self.assertNotIn("splash show", self.calls_list())

    def test_resume_without_start_on_wake_opens_the_menu(self):
        with open(self.path("run", "suspended"), "w", encoding="ascii") as out:
            out.write("1\n")
        self.host_up()
        proc = self.start("--no-start-on-wake")
        self.assertTrue(self.wait_for(lambda: self.starts()), self.calls_list())
        output = self.stop(proc)
        self.assertEqual(self.mode(), "menu")
        self.assertIn("Resumed: menu.", output)
        self.assertFalse(os.path.exists(self.path("run", "suspended")))

    # --- maintenance and failures ---------------------------------------------------------------
    def test_maintenance_mode_quits_the_splash_and_exits(self):
        open(self.path("maintenance"), "w", encoding="ascii").close()
        proc = self.start()
        self.assertEqual(proc.wait(timeout=10), 0)
        self.assertEqual(self.calls_list(), ["splash quit"])

    def test_failed_kiosk_unit_leaves_the_login_prompt(self):
        self.host_up()
        self.behave("fail")
        proc = self.start()
        self.assertEqual(proc.wait(timeout=15), 0)
        self.assertIn("splash quit", self.calls_list())
        self.assertIn("hit its start limit; leaving the screen to the login prompt", proc.communicate()[0])

    def test_restart_with_the_menu_restarts_a_running_kiosk(self):
        with open(self.state, "w", encoding="ascii") as out:
            out.write("active\n")
        self.behave("stay")
        proc = self.start("--no-start-on-boot")
        self.assertTrue(self.wait_for(lambda: self.starts()), self.calls_list())
        self.stop(proc)
        calls = self.calls_list()
        self.assertLess(calls.index("systemctl stop moonlight-kiosk.service"),
                        calls.index("systemctl start moonlight-kiosk.service"))

    # --- before a suspend -----------------------------------------------------------------------
    def test_sleep_stops_everything_and_shows_the_loading_screen(self):
        with open(self.state, "w", encoding="ascii") as out:
            out.write("active\n")
        with open(self.path("run", "mode"), "w", encoding="ascii") as out:
            out.write("stream\n")
        proc = self.start(command="sleep")
        self.assertEqual(proc.wait(timeout=10), 0)
        calls = self.calls_list()
        self.assertEqual(calls[:2], ["systemctl stop moonlightos-console.service",
                                     "systemctl stop moonlight-kiosk.service"])
        self.assertIn("splash show", calls)
        self.assertTrue(os.path.exists(self.path("run", "suspended")))
        self.assertEqual(self.mode(), "")

    def test_bad_arguments(self):
        self.assertEqual(self.start("--mac", "02:ab").wait(timeout=10), 2)
        proc = subprocess.run([sys.executable, HELPER, "run"], capture_output=True, timeout=10, check=False)
        self.assertEqual(proc.returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
