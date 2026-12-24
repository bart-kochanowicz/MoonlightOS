#!/usr/bin/env python3
"""Local test of the capability groups in ansible/site.yml (AC-SKY-PROFILE). Run by scripts/validate.sh.

    python3 ansible/tests/test-profiles.py

Asks ansible-playbook which hosts and tasks each play would have for three inventories. Nothing runs
on any host.
"""

import os
import re
import shutil
import subprocess
import tempfile
import unittest

ANSIBLE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GAMING = ["hardware", "boot", "moonlight", "kiosk", "power"]


def roles_per_host(groups, playbook="site.yml", tags=None):
    """{host: [role, ...]} in the order a run applies them; groups is {group: [host, ...]}."""
    with tempfile.TemporaryDirectory() as tmp:
        inventory = os.path.join(tmp, "hosts.ini")
        with open(inventory, "w", encoding="utf-8") as handle:
            for group, hosts in groups.items():
                handle.write(f"[{group}]\n" + "".join(f"{host}\n" for host in hosts))
        command = ["ansible-playbook", "-i", inventory, playbook, "--list-hosts", "--list-tasks"]
        if tags:
            command += ["--tags", tags]
        env = {**os.environ, "ANSIBLE_CONFIG": os.path.join(ANSIBLE_DIR, "ansible.cfg"),
               "ANSIBLE_NOCOLOR": "1"}
        result = subprocess.run(command, cwd=ANSIBLE_DIR, env=env, capture_output=True, text=True,
                                check=False)
    if result.returncode != 0:
        raise AssertionError(result.stdout + result.stderr)
    return parse(result.stdout)


def parse(listing):
    applied = {}
    for play in re.split(r"^  play #\d+ ", listing, flags=re.MULTILINE)[1:]:
        hosts_part, _, tasks_part = play.partition("\n    tasks:\n")
        hosts = re.findall(r"^      (\S+)$", hosts_part, flags=re.MULTILINE)
        roles = re.findall(r"^      (\w+) : ", tasks_part, flags=re.MULTILINE)
        for host in hosts:
            for role in roles:
                seen = applied.setdefault(host, [])
                if not seen or seen[-1] != role:
                    seen.append(role)
    return applied


@unittest.skipUnless(shutil.which("ansible-playbook"), "ansible-playbook not installed")
class Profiles(unittest.TestCase):
    def test_gaming_only(self):
        self.assertEqual(roles_per_host({"moonlight_clients": ["tv"]}), {"tv": ["base", *GAMING]})

    def test_agents_only_gets_no_gaming_role(self):
        self.assertEqual(roles_per_host({"agent_hosts": ["box"]}), {"box": ["base", "agent_host", "t3code"]})

    def test_both_groups_apply_base_once(self):
        self.assertEqual(roles_per_host({"moonlight_clients": ["hub"], "agent_hosts": ["hub"]}),
                         {"hub": ["base", *GAMING, "agent_host", "t3code"]})

    def test_two_machines_stay_apart(self):
        self.assertEqual(roles_per_host({"moonlight_clients": ["tv"], "agent_hosts": ["box"]}),
                         {"tv": ["base", *GAMING], "box": ["base", "agent_host", "t3code"]})

    def test_each_role_runs_alone_with_its_tag(self):
        for role in ["base", *GAMING, "agent_host", "t3code"]:
            with self.subTest(role=role):
                self.assertEqual(roles_per_host({"moonlight_clients": ["hub"], "agent_hosts": ["hub"]}, tags=role),
                                 {"hub": [role]})

    def test_a_gaming_role_in_the_base_play_is_noticed(self):
        with open(os.path.join(ANSIBLE_DIR, "site.yml"), encoding="utf-8") as handle:
            site = handle.read()
        wrong = site.replace("      tags: [base]\n", "      tags: [base]\n    - role: kiosk\n", 1)
        self.assertNotEqual(site, wrong)
        with tempfile.NamedTemporaryFile("w", dir=ANSIBLE_DIR, prefix=".test-site-", suffix=".yml",
                                         encoding="utf-8") as playbook:
            playbook.write(wrong)
            playbook.flush()
            roles = roles_per_host({"agent_hosts": ["box"]}, playbook=os.path.basename(playbook.name))
        self.assertEqual(roles, {"box": ["base", "kiosk", "agent_host", "t3code"]})


if __name__ == "__main__":
    unittest.main()
