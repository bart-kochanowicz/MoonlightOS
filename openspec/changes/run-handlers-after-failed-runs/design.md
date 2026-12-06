# Design

## Context

See proposal.md. The base role notifies `Restart journald`, `Reload sysctl` and `Reload sshd`; the
kiosk role notifies `Reload systemd` and `Restart kiosk`; the moonlight role notifies
`Reinstall Moonlight package` and `Restart kiosk`. Ansible runs notified handlers at the end of the play
or at `meta: flush_handlers`, and by default skips them on a host whose run failed.

## Decisions

**`force_handlers = true` in `ansible.cfg` rather than per play or on the command line.** Every
documented command (`ansible-playbook site.yml ...`) picks it up without a new flag to remember.
Alternatives:

- `force_handlers: true` in `site.yml`. Equivalent for this playbook, but the setting in `ansible.cfg`
  also covers ad hoc playbooks run from `ansible/`, such as the template test.
- Flushing handlers at the end of each role. Rejected: it still loses handlers when a task in the same
  role fails, and it changes the order in which the kiosk restarts.

**Handlers that run after a failure are safe here.** Each one reloads or restarts a service whose
configuration was already written and, for sshd, validated with `sshd -t`. `Restart kiosk` still
honours maintenance mode.

## Risks / Trade-offs

- [A handler runs against a half-configured kiosk, for example the unit is installed but Moonlight is
  not] → the kiosk fails to start and falls back to the tty1 login prompt after the start limit, which
  is the documented failure path; the next successful run restarts it.

## Evidence

Rehearsal on an OrbStack Debian 13 amd64 machine: the sshd drop-in was removed, then the full playbook
ran and failed at the package checksum check in the moonlight role. Without the setting, zero handlers
ran and sshd was not reloaded; with `ANSIBLE_FORCE_HANDLERS=1`, `Reload sshd` ran and the sshd journal
shows the reload.
