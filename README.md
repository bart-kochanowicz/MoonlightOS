# MoonlightOS

A dedicated game-streaming client for the TV: Debian 13 minimal on a Lenovo ThinkCentre M720q Tiny,
booting straight into [Moonlight Qt](https://github.com/moonlight-stream/moonlight-qt) full screen,
operated with an Xbox-compatible controller, streaming 4K 60 FPS HEVC from a Sunshine host.

No Steam, no Gamescope, no desktop environment. The default session draws directly with DRM/KMS;
a cage (Wayland kiosk) session is kept as a fallback.

> Status (2026-12-09): the client runs on the M720q and the LG TV in console mode. It boots or wakes
> straight into Steam Big Picture on the PC (waking the PC), with only the MoonlightOS logo and a
> loader on screen until the stream shows; the Moonlight menu opens only on request. The controller
> puts the client, the TV and the PC to sleep and wakes them, and "Sleep" in Big Picture does the
> same from the PC. The DRM renderer is on trial (`trial-drm-renderer`). Not every acceptance
> criterion has a recorded result yet (for example the 10-minute AC-STREAM-* runs, network loss, an
> offline boot): see the [HW] register in [`docs/implementation-plan.md`](docs/implementation-plan.md)
> and `openspec list`.

## Hardware

| Role | Hardware |
| --- | --- |
| Client | Lenovo M720q Tiny, Core i3-8100T, Intel UHD 630, 8 GB RAM, 256 GB SSD |
| Display | LG TV through an active DisplayPort 1.2 → HDMI 2.0 adapter (UGREEN DP139), 4K 60 Hz at the standard 594 MHz timing |
| Host | Ryzen 7 7800X3D, Radeon RX 7900 XTX, Sunshine |
| Network | Wired, UniFi; client and host may be on different VLANs |
| Controller | GameSir Nova Lite with its 2.4 GHz USB receiver in XInput mode (`3537:1040` while on), in-kernel driver |

## MVP in one paragraph

Power on → hidden GRUB menu (Esc shows it) → the MoonlightOS logo (Plymouth) →
`moonlight-kiosk.service` starts Moonlight Qt 6.2.0 on tty1 as the unprivileged user `moonlight`,
which takes over the screen from the logo → menu on the TV at 3840×2160@60, about 21 s after the
power button → pick host and game with the controller → HEVC stream,
hardware decoded with VA-API (iHD), audio over HDMI → Start+Select+LB+RB ends the stream and returns to
the menu. If Moonlight crashes or exits, systemd restarts it; if it keeps failing, tty1 gets a login
prompt and SSH stays available for repair. Stream starts at 90 Mb/s and goes up to 150 Mb/s only after
the acceptance runs pass. Switching the controller off puts the client to sleep after 15 minutes
(or right away after a Home hold), switching it on wakes it.

Console mode (set up on this client, `kiosk_start_host`) replaces the menu step: after the boot or a
wake the TV keeps the logo with a loader, the client wakes the PC and streams one app (Steam Big
Picture) straight away. Moonlight's menu opens only with Start+Select+LB+RB or when the app cannot
be kept running.

## Repository layout

```
README.md
AGENTS.md                     instructions for coding agents (CLAUDE.md imports it)
openspec/                     specs (current behaviour) and changes (proposals, tasks); see docs/ai-workflow.md
.agents/skills/               agent skills shared by Codex, OpenCode and Claude Code (.claude/skills links here)
skills-lock.json              pinned sources of the installed third-party skills
.github/workflows/            CI: scripts/validate.sh with every tool installed
docs/
  ai-workflow.md              how changes flow through agents: OpenSpec loop, review gates, skills
  implementation-plan.md      phases, acceptance criteria, idempotency check, post-MVP plan, [HW] register
  moonlight-qt-on-debian.md   upstream check: version, install source, Qt version, embedded/gpuslow
  first-test-m720q.md         step-by-step manual vertical test on the M720q (phase 1, kept as a record)
  troubleshooting.md          diagnostic checklist (kiosk, display, VA-API, audio, controller, VLANs)
  home-assistant.md           power events to a Home Assistant webhook and the TV's wake: contract, example
  acceptance-test-report.md   template for recording measurements
packaging/moonlight-qt/patches/  MoonlightOS quilt patches to Moonlight Qt (quiet start app launch, no cursor)
scripts/
  build-moonlight-deb.sh      builds moonlight-qt_6.2.0-1moonlightos<N>_amd64.deb with upstream's
                              packaging recipe and the MoonlightOS patches
  validate.sh                 local checks (lint, syntax, templates, agent setup, addresses, OpenSpec)
  make-power-sound.py         regenerates the power sound (original 4 kHz beep, standard-library Python)
  make-boot-logo.py           regenerates the boot logo (original crescent and wordmark, standard-library Python)
  make-loader-dot.py          regenerates the loading screen's dot (standard-library Python)
  make-tv-edid.py             makes a pinned TV EDID with a lower 4K60 pixel clock, for weak DP-to-HDMI links
artifacts/                    the built .deb goes here (ignored by Git)
ansible/
  site.yml                    base → hardware → boot → moonlight → kiosk → power
  inventory/hosts.example.yml example inventory (documentation addresses only)
  inventory/group_vars/       shared settings (bitrate, session type, ALSA PCM, package checksum,
                              boot screen, power)
  roles/base/                 Debian 13 check, SSH drop-in, persistent journal, quiet console
  roles/hardware/             i915 firmware, Mesa, iHD VA-API, tools, ALSA default → HDMI,
                              optional pinned TV EDID (scripts/make-tv-edid.py)
  roles/boot/                 hidden GRUB menu in text mode (Esc shows it), no GRUB text or cursor,
                              quiet kernel line, Plymouth with the MoonlightOS logo and loader
                              (also the console's loading screen), handed over to Moonlight
                              without a black screen (moonlightos-splash)
  roles/moonlight/            install the .deb (checksum verified), EGLFS plugin, fonts; clears Qt's
                              QML cache when the package changes
  roles/kiosk/                kiosk user, PAM, systemd unit, session launcher, Moonlight settings,
                              moonlightos-maintenance / -pair / -diag helpers, login prompt in
                              maintenance mode, the console: loading screen, start app after boot
                              and wake, menu on request (kiosk-console)
  roles/power/                wake with the controller (USB root hub wakeup), suspend after the
                              controller has been off for a while or right away after a Home hold,
                              power sound on the internal speaker, power events to Home Assistant
                              and the TV's magic packet (power-notify), suspend when the PC goes to
                              sleep during a stream (host-sleep)
  tests/                      offline tests: renders the templates and checks them (kiosk, boot, power);
                              power-notify, kiosk-session, kiosk-console, pad-sleep, host-sleep and
                              moonlightos-splash with stubs
```

## Moonlight Qt: version and source

**Moonlight Qt 6.2.0**, built locally as a Debian 13 amd64 package with upstream's own packaging recipe
([`cgutman/moonlight-packaging`](https://github.com/cgutman/moonlight-packaging), target `amd64`/`trixie`,
pinned commit), against Debian's Qt 6.8.2. Upstream publishes no amd64 Debian package, and the official
AppImage is built without DRM/EGLFS support, so a local build of the upstream recipe is the only official
path to direct DRM/KMS on Debian 13 x86-64. The qmake options `embedded` and `gpuslow` are not used; their
effects are set at run time (`HAS_DESKTOP_ENVIRONMENT=0`, `GL_IS_SLOW=0/1`). Two MoonlightOS patches
(`packaging/moonlight-qt/patches/`, version `6.2.0-1moonlightos5`) make the console's start app launch
show only the logo on black instead of Moonlight's own screens, with no mouse cursor. Details and code references:
[`docs/moonlight-qt-on-debian.md`](docs/moonlight-qt-on-debian.md).

## Quick start

1. **Build the package** (any x86-64 Linux machine with Docker; Apple Silicon works through emulation, slowly):

   ```sh
   scripts/build-moonlight-deb.sh
   # → artifacts/moonlight-qt_6.2.0-1moonlightos5_amd64.deb and its SHA-256
   ```

2. **Manual vertical test on the M720q** (before any automation):
   follow [`docs/first-test-m720q.md`](docs/first-test-m720q.md) and fill in
   [`docs/acceptance-test-report.md`](docs/acceptance-test-report.md).

3. **Configure Ansible** on your workstation:

   ```sh
   cd ansible
   ansible-galaxy collection install -r requirements.yml
   cp inventory/hosts.example.yml inventory/hosts.yml     # real address and admin user, not committed
   $EDITOR inventory/group_vars/moonlight_clients.yml     # moonlight_deb_sha256, ALSA PCM, renderer
   ansible-playbook site.yml --ask-become-pass
   ```

4. **Pair** with the controller in the Moonlight UI, or over SSH when the host is on another VLAN:
   `sudo moonlightos-pair <sunshine-address>` and enter the printed PIN in the Sunshine web UI. The
   helper returns by itself once the host is paired (exit code 0) or after 10 minutes.

5. **Check idempotency**: a second `ansible-playbook site.yml` run must report `changed=0`
   (see [`docs/implementation-plan.md`](docs/implementation-plan.md#idempotency-check)).

## Operating the client

| Task | How |
| --- | --- |
| End a stream | Controller: Start+Select+LB+RB. Keyboard: Ctrl+Alt+Shift+Q |
| Statistics overlay | Controller: Select+LB+RB+X. Keyboard: Ctrl+Alt+Shift+S |
| GRUB menu (recovery, rescue boot) | Keyboard: Esc during the 2 s after the Lenovo logo; see `docs/troubleshooting.md`, section 9 |
| Diagnostics report | `sudo moonlightos-diag` |
| Stop the kiosk for repair (stays off after reboot) | `sudo moonlightos-maintenance on` |
| Back to kiosk | `sudo moonlightos-maintenance off` |
| Moonlight log | `journalctl -b -t moonlight-kiosk` |
| Kiosk starts, stops and restarts | `journalctl -b -u moonlight-kiosk` |
| Stream statistics of the last session | `journalctl -b -t moonlight-kiosk -o cat \| grep -A16 "Global video stats"` |
| Put the client to sleep | Hold Home on the controller until it switches off; the client suspends right away, and during a stream it ends the stream first. Or switch the controller off; it suspends after 15 minutes (`power_pad_sleep_grace_sec`), but not while a stream runs |
| Wake the client | Switch the controller on, or press the power button |
| Put the client to sleep from the PC | Choose "Sleep" (or "Shut down") in Big Picture during a stream; when the host stays silent for 10 s (`power_host_sleep_wait_sec`, role default 30) the client suspends and the TV goes off. A PC restart during a stream does the same. Off: `power_host_sleep_enabled: false` |
| Why it did or did not sleep | `journalctl -b -t moonlightos-pad-sleep`; Home holds: `journalctl -b -t moonlightos-pad-guide`; after the PC went away: `journalctl -b -t moonlightos-host-sleep` |
| Play the power sound by hand | `sudo systemctl start moonlightos-wake-sound.service` |
| Turn the power sound off or change it | `power_sound_on_boot` / `_on_wake` / `_on_sleep` / `_on_poweroff`, `power_sound_mixer` (volume); regenerate the file with `scripts/make-power-sound.py`; re-run the playbook |
| Turn Home-button sleep off | `power_guide_sleep_enabled: false`, re-run the playbook |
| TV on and host awake with the client (Home Assistant) | `power_events_url` (webhook, a secret) and `power_events_tv_mac` in `host_vars`, re-run the playbook; see `docs/home-assistant.md` |
| Power events sent and their result | `journalctl -b -t moonlightos-power-events` (sleep: `-b -1`) |
| Switch renderer for an A/B test | `kiosk_prefer_drm_renderer: true/false`, re-run the playbook |
| Switch to the cage fallback session | `kiosk_session: cage`, re-run the playbook |
| Console mode: Steam Big Picture right after boot and wake | `kiosk_start_host` (and `kiosk_start_host_mac` to wake the host) in `host_vars`, re-run the playbook. App name: `kiosk_start_app`. Until the stream starts the TV shows the logo with a loader, never the Moonlight menu. Log: `journalctl -b -t moonlightos-console` |
| Open the Moonlight menu in console mode | Start+Select+LB+RB, in a stream or on the loading screen. The menu stays until the next boot or wake. By hand: `sudo systemctl stop moonlightos-console` then `echo menu \| sudo -u moonlight tee /run/moonlightos/kiosk/mode` and `sudo systemctl start moonlight-kiosk` |

## Local validation

```sh
python -m pip install -r requirements-dev.txt   # once: the pinned versions CI uses
scripts/validate.sh
```

Runs `bash -n` and shellcheck on every shell script in the repository, yamllint, the agent setup check (`AGENTS.md`, skill links), the address
check (no real IPv4 addresses outside the documentation ranges), `openspec validate`,
`ansible-inventory`, `ansible-playbook --syntax-check`, an offline render and check of all templates
(kms, kms+DRM and cage sessions, power settings, the GRUB drop-in sourced like `update-grub` does,
the boot settings the role must refuse), and ansible-lint. Tools that are not installed are skipped with a message;
CI runs the same script with all of them installed, at the versions pinned in `requirements-dev.txt`,
`ansible/requirements.yml` and `.github/workflows/validate.yml`.

## Working with AI agents

The repository is set up for any coding agent (Codex, Claude Code, OpenCode, others) without favouring
one: shared instructions in [`AGENTS.md`](AGENTS.md), shared skills in `.agents/skills/`, and
spec-driven changes with [OpenSpec](https://openspec.dev/) in `openspec/`. The flow, the human review
gates and the skills are described in [`docs/ai-workflow.md`](docs/ai-workflow.md).

## Out of scope for the MVP

Waking the client over the network is not done (the controller wakes it). The host's Wake-on-LAN
and the LG TV's power and input are done by Home Assistant from the client's power events
(`docs/home-assistant.md`); that automation lives outside this repository. A custom ISO, HDR, MQTT and LG remote control are separate extensions. See [`docs/implementation-plan.md`](docs/implementation-plan.md).
