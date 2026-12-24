#!/usr/bin/env python3
"""Local test of scripts/find-real-addresses.sh (AC-REPO-2). Run by scripts/validate.sh.

    python3 ansible/tests/test-find-real-addresses.py

Runs the script in a temporary Git repository. Forbidden addresses are put together from parts, or this
file itself would fail the check.
"""

import os
import subprocess
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "scripts", "find-real-addresses.sh")


def address(*octets, prefix=""):
    return ".".join(str(octet) for octet in octets) + prefix


def hits(text, ignored=False):
    with tempfile.TemporaryDirectory() as repo:
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        subprocess.run(["git", "init", "-q", repo], check=True, env=env)
        with open(os.path.join(repo, "file.txt"), "w", encoding="utf-8") as handle:
            handle.write(text + "\n")
        if ignored:
            with open(os.path.join(repo, ".gitignore"), "w", encoding="utf-8") as handle:
                handle.write("file.txt\n")
        result = subprocess.run([SCRIPT], cwd=repo, env=env, capture_output=True, text=True, check=True)
        return [line.split(":", 2)[2] for line in result.stdout.splitlines()]


class RealAddresses(unittest.TestCase):
    def test_examples_and_whole_blocks_pass(self):
        for text in ("192.0.2.10", "198.51.100.0/24", "127.0.0.1", "0.0.0.0", "10.0.0.0/8,", "100.64.0.0/10",
                     "169.254.0.0/16", "172.16.0.0/12", "192.168.0.0/16", "224.0.0.0/4", "240.0.0.0/4"):
            with self.subTest(text=text):
                self.assertEqual(hits(text), [])

    def test_everything_else_is_reported(self):
        for text in (address(192, 168, 1, 20), address(10, 0, 0, 5), address(203, 0, 113, 9),
                     address(192, 168, 1, 0, prefix="/24"), address(10, 0, 0, 0, prefix="/16"),
                     address(10, 0, 0, 0, prefix="/80"), address(10, 0, 0, 0), address(192, 168, 0, 0)):
            with self.subTest(text=text):
                self.assertEqual(hits(f"value: {text} # note"), [text])

    def test_a_block_does_not_hide_an_address_on_the_same_line(self):
        real = address(192, 168, 1, 20)
        self.assertEqual(hits(f"192.168.0.0/16 {real}"), [real])

    def test_ignored_files_may_hold_real_addresses(self):
        self.assertEqual(hits(address(192, 168, 1, 20), ignored=True), [])


if __name__ == "__main__":
    unittest.main()
