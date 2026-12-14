#!/usr/bin/env python3
"""[LOCAL] Check the pairing helper's certificate detection without stopping the kiosk."""

from pathlib import Path
import subprocess
import tempfile
import unittest

HELPER = Path(__file__).resolve().parents[1] / "roles/kiosk/files/moonlightos-pair"


class PairingTest(unittest.TestCase):
    def setUp(self):
        # Run only the real matcher. The rest of the script needs root and systemd.
        source = HELPER.read_text(encoding="utf-8")
        start = source.index("host_paired() {")
        self.matcher = source[start:source.index("\n}", start) + 2]
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.conf = Path(tmp.name) / "Moonlight.conf"

    def paired(self, host, entries):
        self.conf.write_text("[hosts]\n" + entries, encoding="utf-8")
        script = self.matcher + '\nhost=$1; conf=$2; host_paired'
        result = subprocess.run(["bash", "-c", script, "pair", host, str(self.conf)],
                                capture_output=True, text=True, timeout=5)
        self.assertIn(result.returncode, (0, 1), result.stderr)
        return result.returncode == 0

    def test_moonlight_lowercases_manual_dns_name(self):
        entries = r"""1\localaddress=192.0.2.10
1\srvcert=@ByteArray(old)
2\localaddress=192.0.2.10
2\manualaddress=pc.example.
"""
        self.assertFalse(self.paired("PC.Example.", entries))
        self.assertTrue(self.paired("PC.Example.", entries + r"2\srvcert=@ByteArray(new)"))

    def test_mixed_case_stored_name_with_port(self):
        entries = "1\\remoteaddress=PC.Example:47989\n1\\srvcert=@ByteArray(cert)\n"
        self.assertTrue(self.paired("pc.example", entries))
        self.assertFalse(self.paired("other.example", entries))

    def test_ipv6_scope_keeps_its_case(self):
        entries = "1\\ipv6address=fe80::1%ethA\n1\\srvcert=@ByteArray(cert)\n"
        self.assertTrue(self.paired("[fe80::1%ethA]:47989", entries))
        self.assertFalse(self.paired("[fe80::1%etha]:47989", entries))


if __name__ == "__main__":
    unittest.main()
