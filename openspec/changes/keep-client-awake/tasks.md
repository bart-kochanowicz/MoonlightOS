# Tasks

## 1. Role [LOCAL]

- [x] 1.1 Add `power_always_on` (role default false, inventory true) with an assert; verify that the render test refuses "yes"
- [x] 1.2 Mask or unmask the sleep targets and install or remove the logind drop-in
- [x] 1.3 Let `power_always_on` override the three sleep triggers; verify with the assert in `ansible/tests/render-templates.yml`
- [x] 1.4 Update `README.md`, `docs/troubleshooting.md` and `docs/implementation-plan.md` (AC-POWER-ALWAYS-ON)
- [x] 1.5 Run `scripts/validate.sh`; verify it ends with `All local checks passed.`

## 2. On the client [HW]

- [x] 2.1 Run the playbook (`--tags power`) twice; verify the second run reports `changed=0` (2026-12-23: changed=10, then changed=0)
- [x] 2.2 Verify that the targets are masked, `CanSuspend` is `no` and no sleep helper runs (2026-12-23)
- [ ] 2.3 Leave the controller off for more than 15 minutes with no SSH session; verify that `uptime` and the journal show no suspend
- [ ] 2.4 Switch the TV off and on; verify that the client stays reachable and the picture comes back
- [ ] 2.5 Reboot; verify that the targets are still masked and SSH answers
