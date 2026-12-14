# Tasks

## 1. Kiosk log [LOCAL]

- [x] 1.1 Add `SyslogIdentifier=` (the service name without `.service`) to `moonlight-kiosk.service.j2`, update the repair comment in the unit to `journalctl -b -t`, and add an assertion to `ansible/tests/render-case.yml` that the rendered unit contains `SyslogIdentifier=moonlight-kiosk`
- [x] 1.2 Add `MOONLIGHTOS_LOG_ID` to `moonlightos.conf.j2`, read Moonlight's lines in `moonlightos-diag` with `journalctl -b -t "$MOONLIGHTOS_LOG_ID"`, and report restarts from `systemctl show -p NRestarts`
- [x] 1.3 Replace `journalctl -u moonlight-kiosk` for Moonlight output with `journalctl -t moonlight-kiosk` in `README.md`, `docs/troubleshooting.md` and `docs/implementation-plan.md`, keeping `-u` where only start and stop lines are meant

## 2. Pairing helper [LOCAL]

- [x] 2.1 In `moonlightos-pair`, start the pairing unit without `--wait` and with `SyslogIdentifier=moonlightos-pair`, poll the kiosk user's `Moonlight.conf` for the host's `srvcert`, stop the unit when it appears, give up when the pairing log shows `Incorrect PIN` or after `MOONLIGHTOS_PAIR_TIMEOUT` seconds (default 600), and exit 0 only if the host is paired
- [x] 2.2 Test the certificate check against sample `Moonlight.conf` files (paired, added but not paired, other host, address with port, IPv6 with and without brackets and port), and verify the results with both macOS awk and Debian's mawk. Also matched the real kiosk `Moonlight.conf` on the M720q (paired host with and without port: paired; other address: not paired)
- [x] 2.3 Update the pairing text in `README.md` and `docs/troubleshooting.md`
- [x] 2.4 Compare DNS names case-insensitively when checking for a certificate. Cover mixed-case names, two entries sharing an IP address, ports and IPv6 scope IDs in `ansible/tests/test-moonlightos-pair.py`.

## 3. Integration [LOCAL]

- [x] 3.1 Run `openspec validate fix-kiosk-logs-and-pair-exit --strict` and `scripts/validate.sh`, and verify it ends with `All local checks passed.`

## 4. Hardware [HW]

- [x] 4.1 Run the playbook twice; verify the first run restarts the kiosk once and the second reports `changed=0`. 2026-12-07: first run restarted the kiosk once, second run `changed=0`. 2026-12-08: with all roles applied, every second run reported `changed=0` and ran no handlers, so the kiosk was not restarted (runs after the EDID pin removal, PR #16, and PR #17)
- [ ] 4.2 After a stream, verify `journalctl -b -t moonlight-kiosk` shows `Renderer '` and a `Global video stats` block, and that `sudo moonlightos-diag` shows them in its Moonlight section. 2026-12-08 so far: the journal of a boot with a stream (12:06) has `Renderer 'EGL/GLES' with 'VAAPI' backend chosen` and a `Global video stats` block under `-t moonlight-kiosk`. Still open: `moonlightos-diag` after a stream in the current boot (it reads only the current boot). 2026-12-14: after a 13-minute 4K60 HEVC stream in the current boot, `sudo moonlightos-diag` (Moonlight package `6.2.0-1moonlightos5`) showed in its "Moonlight (current boot)" section `Renderer 'DRM' with 'VAAPI' backend chosen` and the last `Global video stats` block (59.96 FPS rendered, 0.00% network drops, 0.02% jitter drops, 0.66 ms average decode). Waiting for a human to tick the box
- [ ] 4.3 Run `sudo moonlightos-pair <sunshine-address>` for a host that is not paired yet, enter the PIN, and verify the helper returns by itself with exit code 0 and the kiosk menu comes back. On 2026-12-14 Moonlight saved the DNS name in lowercase and the helper timed out despite successful pairing. Repeat with a mixed-case name after the fix. The fixed helper was copied to the M720q by hand the same day, and its check matched the real `Moonlight.conf` entry given in upper case, with and without a port. No pairing has been run with it yet.
- [ ] 4.4 Run it with a wrong PIN; verify it returns within seconds with a non-zero exit code and the kiosk menu comes back. Run it with `MOONLIGHTOS_PAIR_TIMEOUT=60` and no PIN; verify it returns after about a minute the same way

## Workflow follow-up

- Archive after the [HW] tasks are done.
