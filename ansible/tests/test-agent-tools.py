#!/usr/bin/env python3
"""Local test of the pins for the agent user's tools (AC-SKY-TOOLCHAIN). Run by scripts/validate.sh.

    python3 ansible/tests/test-agent-tools.py

Compares files of the repository with each other; nothing is downloaded.
"""

import json
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
ROLE = "ansible/roles/agent_host/"


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
        return handle.read()


def packages(config):
    return re.findall(r"^  - name: (.+)$", config, flags=re.MULTILINE)


def problems(config, checksums):
    """What is not pinned: packages without an exact version, or without a checksum for x86-64."""
    found = []
    ids = [entry["id"] for entry in checksums["checksums"] if re.fullmatch(r"[0-9A-Fa-f]{64,128}", entry["checksum"])]
    for package in packages(config):
        name, _, version = package.partition("@")
        # openai/codex tags its releases rust-v1.2.3.
        if not re.fullmatch(r"(rust-)?v?\d+\.\d+\.\d+", version):
            found.append(f"{package}: no exact version")
        project = name.split("/")[-1]
        number = version.removeprefix("rust-").removeprefix("v")
        if not any(re.search(rf"/(rust-)?v?{re.escape(number)}/", entry) and project in entry and re.search(r"amd64|x86_64|x64", entry)
                   for entry in ids):
            found.append(f"{package}: no checksum for x86-64")
    registry = re.search(r"^    ref: (v\d+\.\d+\.\d+)$", config, flags=re.MULTILINE)
    if not registry or not any(entry.endswith(f"/aqua-registry/{registry[1]}/registry.yaml") for entry in ids):
        found.append("registry: no exact version or no checksum")
    if not re.search(r"^checksum:\n  enabled: true\n  require_checksum: true$", config, flags=re.MULTILINE):
        found.append("checksums are not required")
    return found


class AgentTools(unittest.TestCase):
    def setUp(self):
        self.config = read(ROLE + "files/aqua.yaml")
        self.checksums = json.loads(read(ROLE + "files/aqua-checksums.json"))

    def test_everything_is_pinned(self):
        self.assertGreater(len(packages(self.config)), 3)
        self.assertEqual(problems(self.config, self.checksums), [])

    def test_a_version_without_its_checksum_is_noticed(self):
        for package in packages(self.config):
            with self.subTest(package=package):
                raised = self.config.replace(package, re.sub(r"\d+$", "999", package))
                self.assertEqual(len(problems(raised, self.checksums)), 1)

    def test_loose_settings_are_noticed(self):
        for old, new in (("require_checksum: true", "require_checksum: false"), ("ref: v", "ref: main # v")):
            with self.subTest(new=new):
                self.assertEqual(len(problems(self.config.replace(old, new), self.checksums)), 1)

    def test_openspec_is_the_version_ci_uses(self):
        ci = re.search(r"@fission-ai/openspec@(\S+)", read(".github/workflows/validate.yml"))[1]
        self.assertIn(f"\nagent_host_openspec_version: {ci}\n", read(ROLE + "defaults/main.yml"))

    def test_the_agents_do_not_update_themselves(self):
        environment = read(ROLE + "vars/main.yml")
        for name in ("DISABLE_AUTOUPDATER", "OPENCODE_DISABLE_AUTOUPDATE"):
            self.assertIn(f'\n  {name}: "1"\n', environment)

    def test_t3code_is_pinned_and_reached_through_ssh_only(self):
        role = "ansible/roles/t3code/"
        self.assertRegex(read(role + "defaults/main.yml"), r'\nt3code_version: "\d+\.\d+\.\d+"\n')
        self.assertRegex(read(role + "defaults/main.yml"), r"\n  x64: [0-9a-f]{64}\n")
        self.assertIn("{ name: T3CODE_HOST, value: 127.0.0.1 }", read(role + "tasks/main.yml"))
        policy = json.loads(read(role + "files/policy.json"))
        self.assertEqual(policy["limits"], {"connect": False, "telemetry": False})
        self.assertEqual(policy["settings"], {"autoUpdateProviders": {"value": False, "locked": True}})

    def test_the_playbook_never_restarts_t3code(self):
        tasks = read("ansible/roles/t3code/tasks/main.yml") + read("ansible/roles/t3code/tasks/install.yml")
        self.assertNotIn("notify:", tasks)
        self.assertNotRegex(tasks, r"cmd: .*service restart|state: restarted")

    def test_no_docker_daemon(self):
        listed = re.search(r"^agent_host_tool_packages:\n((?:  - .+\n)+)", read(ROLE + "defaults/main.yml"),
                           flags=re.MULTILINE)[1]
        for package in ("docker.io", "docker-ce", "podman-docker"):
            self.assertNotIn(f"- {package}\n", listed)


if __name__ == "__main__":
    unittest.main()
