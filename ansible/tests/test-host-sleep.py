#!/usr/bin/env python3
"""Local test of ansible/roles/power/files/host-sleep. Run by scripts/validate.sh.

    python3 ansible/tests/test-host-sleep.py

The helper runs as a subprocess with stub journalctl, systemctl and loginctl. The journalctl stub
prints scripted Moonlight log lines, each after a delay, then waits. A host that is gone is
192.0.2.1 (TEST-NET-1: connects time out or fail, nothing answers). A host that is up is 127.0.0.1,
where a connection is accepted by a listener or, without one, refused (which counts as up).
"""

import os
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "roles", "power", "files",
                      "host-sleep")
GONE = "192.0.2.1"
UP = "127.0.0.1"
LOST = "Connection terminated: -1"


class HostSleepTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = self.tmp.name
        self.calls = self.path("calls")
        self.script = self.path("journal-script")
        self.stub("journalctl", f"""echo "journalctl $*" >> '{self.calls}'
while IFS='|' read -r delay line; do
    sleep "$delay"
    echo "$line"
done < '{self.script}'
exec sleep 600""")
        self.stub("systemctl", f"""echo "systemctl $*" >> '{self.calls}'
exit 0""")
        self.stub("loginctl", f"""case "$1" in
    list-sessions) [ -e '{self.path("slow-guards")}' ] && sleep 4
                   [ -e '{self.path("ssh")}' ] && echo '7 1000 admin -'; exit 0 ;;
    show-session) case "$3" in Remote) echo yes ;; State) echo active ;; esac; exit 0 ;;
esac
exit 1""")
        with socket.socket() as sock:
            sock.bind((UP, 0))
            self.port = sock.getsockname()[1]

    def path(self, *parts):
        return os.path.join(self.dir, *parts)

    def stub(self, name, body):
        path = self.path(name)
        with open(path, "w", encoding="ascii") as out:
            out.write("#!/bin/sh\n" + body + "\n")
        os.chmod(path, 0o755)

    def journal(self, *entries):
        """(delay seconds, line) pairs that the journalctl stub prints in order."""
        with open(self.script, "w", encoding="ascii") as out:
            for delay, line in entries:
                out.write(f"{delay}|{line}\n")

    def listen(self):
        sock = socket.socket()
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((UP, self.port))
        sock.listen(8)
        self.addCleanup(sock.close)

    def write_conf(self, host, console=False):
        with open(self.path("moonlightos.conf.tmp"), "w", encoding="ascii") as out:
            out.write(f"SUNSHINE_HOST={host}\n"
                      "MOONLIGHTOS_SERVICE=moonlight-kiosk.service\n"
                      "MOONLIGHTOS_LOG_ID=moonlight-kiosk\n"
                      f"MOONLIGHTOS_CONSOLE={1 if console else 0}\n")
        os.replace(self.path("moonlightos.conf.tmp"), self.path("moonlightos.conf"))

    def run_helper(self, host, seconds, wait="2", conf_host=True, console=False):
        self.write_conf(host if conf_host else "", console)
        argv = [sys.executable, HELPER, "--wait-sec", wait, "--conf", self.path("moonlightos.conf"),
                "--maintenance-file", self.path("maintenance"), "--port", str(self.port),
                "--probe-interval", "0.5", "--journalctl", self.path("journalctl"),
                "--systemctl", self.path("systemctl"), "--loginctl", self.path("loginctl")]
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                start_new_session=True)
        try:
            output, _ = proc.communicate(timeout=seconds)
            return output, True
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGTERM)
            output, _ = proc.communicate()
            return output, False

    def systemctl_calls(self):
        if not os.path.exists(self.calls):
            return []
        with open(self.calls, encoding="ascii") as calls:
            return [line for line in calls.read().splitlines() if line.startswith("systemctl")]

    # --- the host goes away ---------------------------------------------------------------------
    def test_lost_stream_and_host_gone_suspends(self):
        self.journal((0.2, "Starting video stream"), (0.3, LOST))
        started = time.monotonic()
        output, _ = self.run_helper(GONE, 8)
        self.assertEqual(self.systemctl_calls(),
                         ["systemctl try-restart moonlight-kiosk.service", "systemctl suspend"])
        self.assertIn("Stream lost (code -1)", output)
        self.assertIn("did not answer for 2 s; showing the menu and suspending.", output)
        self.assertGreaterEqual(time.monotonic() - started, 2.5)
        with open(self.calls, encoding="ascii") as calls:
            self.assertIn("journalctl -f -n 0 -o cat SYSLOG_IDENTIFIER=moonlight-kiosk", calls.read())

    def test_console_mode_suspends_without_restarting_the_kiosk(self):
        self.journal((0.2, LOST))
        output, _ = self.run_helper(GONE, 8, console=True)
        self.assertEqual(self.systemctl_calls(), ["systemctl suspend"], output)

    def test_two_lost_streams_suspend_twice(self):
        # The second stream starts well after the first wait (2 s, plus 1 s probes) has run out.
        self.journal((0.2, LOST), (7, "Starting video stream"), (0.2, LOST))
        output, _ = self.run_helper(GONE, 17)
        self.assertEqual(self.systemctl_calls().count("systemctl suspend"), 2, output)

    # --- staying awake --------------------------------------------------------------------------
    def test_graceful_end_does_nothing(self):
        self.journal((0.2, "Starting video stream"), (0.2, "Connection terminated: 0"))
        output, _ = self.run_helper(GONE, 4)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn("The host ended the stream (code 0); staying awake.", output)

    def test_end_without_a_termination_line_does_nothing(self):
        # A quit from the controller: the stream's stats, no "Connection terminated".
        self.journal((0.2, "Starting video stream"), (0.2, "Global video stats"))
        output, _ = self.run_helper(GONE, 4)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertNotIn("Stream lost", output)

    def test_host_that_accepts_stays_awake(self):
        self.listen()
        self.journal((0.2, LOST))
        output, _ = self.run_helper(UP, 4)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn("answers again", output)

    def test_host_that_refuses_is_up(self):
        # Nothing listens on the port: the host is up, Sunshine is not.
        self.journal((0.2, LOST))
        output, _ = self.run_helper(UP, 4)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn("answers again", output)

    def test_new_stream_during_the_wait(self):
        self.journal((0.2, LOST), (0.8, "Starting video stream"))
        output, _ = self.run_helper(GONE, 5)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn("A new stream started; staying awake.", output)

    def test_new_stream_during_the_final_checks(self):
        # The guards take 4 s; the new stream's line arrives while they run, after the wait ran out.
        open(self.path("slow-guards"), "w", encoding="ascii").close()
        self.journal((0.2, LOST), (4, "Starting video stream"))
        output, _ = self.run_helper(GONE, 10)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn("A new stream started; staying awake.", output)
        self.assertNotIn("suspending.", output)

    def test_host_is_read_again_for_each_lost_stream(self):
        # The watcher starts with a host that is gone; the playbook then sets one that is up.
        def change_host():
            time.sleep(0.5)
            self.write_conf(UP)
        thread = threading.Thread(target=change_host)
        thread.start()
        self.journal((1.5, LOST))
        output, _ = self.run_helper(GONE, 5)
        thread.join()
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn(f"waiting up to 2 s for {UP} to answer", output)
        self.assertIn("answers again", output)

    def test_maintenance_mode(self):
        open(self.path("maintenance"), "w", encoding="ascii").close()
        self.journal((0.2, LOST))
        output, _ = self.run_helper(GONE, 5)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn("but not suspending: maintenance mode is on.", output)

    def test_ssh_session(self):
        open(self.path("ssh"), "w", encoding="ascii").close()
        self.journal((0.2, LOST))
        output, _ = self.run_helper(GONE, 5)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn("but not suspending: someone is logged in over SSH.", output)

    def test_no_host_set(self):
        self.journal((0.2, LOST))
        output, ended = self.run_helper(GONE, 4, conf_host=False)
        self.assertTrue(ended, output)
        self.assertEqual(self.systemctl_calls(), [])
        self.assertIn("No Sunshine host is set", output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
