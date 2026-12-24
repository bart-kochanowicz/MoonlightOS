# Skylab

**Always-on personal computing hub for game streaming, AI agents and remote development.**

Skylab is a small Debian 13 PC in the living room, set up from this repository with Ansible. It grows in
phases:

| Part | What it is | State |
| --- | --- | --- |
| **MoonlightOS** | the gaming subsystem: a games console under the TV that streams from the gaming PC | in daily use; the guide is below |
| Always-on operation | the machine stays up while the console sleeps and wakes on top of it | partly: the machine no longer sleeps, the console on top of it is planned ([roadmap](docs/roadmap.md), S2) |
| AI agents and remote development | T3 Code and coding agents on the machine, used from a laptop | in place: an account with a boundary around it, and its tools ([`docs/agent-host.md`](docs/agent-host.md)). Next: T3 Code and the agents in it ([`docs/t3code.md`](docs/t3code.md), S4) |

How the parts fit together, what the homelab around it provides, and which name belongs to what:
[`docs/architecture.md`](docs/architecture.md).

---

<p align="center">
  <img src="docs/images/moonlightos-banner.png" alt="MoonlightOS logo: a crescent moon above the word MoonlightOS, on black, as the TV shows it at boot" width="600">
</p>

<p align="center">
  <b>A small PC under the TV that feels like a games console, and streams your games from the gaming PC.</b>
</p>

## What MoonlightOS is

MoonlightOS is Skylab's gaming subsystem. It turns a Lenovo ThinkCentre M720q Tiny into a streaming box for the living room. It runs
Debian 13 and [Moonlight Qt](https://github.com/moonlight-stream/moonlight-qt). The games run on a
gaming PC with [Sunshine](https://github.com/LizardByte/Sunshine), and the box shows them on the TV
in 4K at 60 frames per second.

It is meant to work like a console, not like a computer:

- **Switch on the controller, and you are in your game library.** The box wakes up, wakes the gaming
  PC and the TV, and opens Steam Big Picture. Until the picture is ready, the TV shows only the
  MoonlightOS logo with a small loader.
- **Hold the Home button, and everything goes to sleep:** the box, the TV and the gaming PC.
  Choosing "Sleep" in Big Picture does the same.
- **No desktop, no mouse cursor, no login screen.** Moonlight's own menu shows only when you ask for
  it (Start+Select+LB+RB) or when the game cannot be started.
- **It can be repaired from another computer.** SSH always works, and a maintenance mode stops the
  TV picture so you can fix things.

The whole setup lives in this repository as Ansible roles, small helper scripts and systemd units.
One playbook run turns a fresh Debian install into the box.

> **Status (2026-12-09):** in daily use on the M720q and an LG TV. Console mode, sleep and wake
> with the controller and from the PC, and the TV and PC automation all work. The DRM renderer is on
> a two-week trial. Some acceptance runs have no recorded result yet; see the [HW] register in
> [`docs/implementation-plan.md`](docs/implementation-plan.md).

## Using it

> **Always on (since 2026-12-23):** `power_always_on: true` keeps the box awake for SSH, so nothing
> below puts it to sleep: not a Home hold, a controller that is off, or **Sleep** on the PC. While
> it waits on the loading screen the box keeps waking the PC, so a PC put to sleep during a stream
> comes back on. To let the PC sleep, stop the picture with `sudo moonlightos-maintenance on`.

### With the controller

| You want to… | Do this |
| --- | --- |
| Start playing | Switch the controller on. Big Picture appears after the PC has woken up (about 20 s from sleep). |
| Go to sleep | Hold **Home** until the controller switches off. The box, the TV and the PC go to sleep. |
| Open Moonlight's menu (other apps, settings) | Press **Start+Select+LB+RB**, in a game or on the loading screen. The menu stays until the next sleep. |
| Show stream statistics | Press **Select+LB+RB+X**. |

If you only switch the controller off, the box goes to sleep by itself after 15 minutes, but never
while a game is streaming. If the PC does not answer, the loading screen says so after 90 seconds
and the menu is one button combination away.

### From the gaming PC

Choose **Sleep** (or **Shut down**) in Big Picture. About 10 seconds later the box and the TV go to
sleep too. With Home Assistant, the PC also goes to sleep when the box does (see
[`docs/home-assistant.md`](docs/home-assistant.md)).

### Over SSH, for maintenance

| You want to… | Command |
| --- | --- |
| Get a full diagnostic report | `sudo moonlightos-diag` |
| Stop the TV picture to work on the box (stays off after a reboot) | `sudo moonlightos-maintenance on`, and `off` to go back |
| Pair with a Sunshine PC | `sudo moonlightos-pair <sunshine-address>`, then enter the printed PIN in Sunshine's web UI |
| See what the console did (loading, stream, menu) | `journalctl -b -t moonlightos-console` |
| See Moonlight's own log | `journalctl -b -t moonlight-kiosk` |
| See why the box did or did not sleep | `journalctl -b -t moonlightos-pad-sleep`, `-t moonlightos-pad-guide`, `-t moonlightos-host-sleep` |
| Open the GRUB menu (recovery) | Press **Esc** on a keyboard during the 2 s after the Lenovo logo |

When something does not work, [`docs/troubleshooting.md`](docs/troubleshooting.md) has a checklist
for each part: display, video decoding, audio, controller, network, sleep and the boot screen.

## The hardware

| Part | What is used here |
| --- | --- |
| The box | Lenovo M720q Tiny: Core i3-8100T, Intel UHD 630, 8 GB RAM, 256 GB SSD |
| Display | LG TV, through an active DisplayPort 1.2 → HDMI 2.0 adapter (UGREEN DP139), 4K at 60 Hz |
| Gaming PC | Ryzen 7 7800X3D, Radeon RX 7900 XTX; Windows and Bazzite as a dual boot, each with Sunshine and Steam ([`docs/dual-boot-host.md`](docs/dual-boot-host.md)) |
| Network | Wired. The box and the PC may be on different VLANs |
| Controller | GameSir Nova Lite with its 2.4 GHz USB receiver, in XInput mode |

## Setting it up

You need a PC with Docker to build the Moonlight package, and Ansible on the computer you work from.

1. **Build Moonlight.** Upstream does not publish a package for Debian on x86, so it is built here
   with upstream's own recipe. This takes a while, and longer on Apple Silicon (emulation):

   ```sh
   scripts/build-moonlight-deb.sh
   # → artifacts/moonlight-qt_6.2.0-1moonlightos5_amd64.deb and its SHA-256
   ```

2. **Install Debian 13** (minimal, with SSH) on the box, and install your key: `ssh-copy-id <admin>@<box>`.
   The playbook turns password logins over SSH off, and stops if there is no key.

3. **Tell Ansible about your box** and run the playbook:

   ```sh
   cd ansible
   ansible-galaxy collection install -r requirements.yml
   cp inventory/hosts.example.yml inventory/hosts.yml     # your box's address and admin user (not committed)
   $EDITOR inventory/group_vars/moonlight_clients.yml     # package checksum, audio output, renderer
   ansible-playbook site.yml --ask-become-pass
   ```

   Settings for this one box go to `inventory/host_vars/<box>.yml`, which Git ignores: the gaming
   PC's address and MAC for console mode (`kiosk_start_host`, `kiosk_start_host_mac`), and the
   Home Assistant webhook and the TV's MAC (`power_events_url`, `power_events_tv_mac`).

4. **Pair** with your gaming PC: `sudo moonlightos-pair <sunshine-address>` on the box. A second
   system on the same PC (dual boot) is paired by a DNS name; see
   [`docs/dual-boot-host.md`](docs/dual-boot-host.md).

5. **Run the playbook again.** It must report `changed=0`. Every role is written so that a second run
   changes nothing.

The first time on new hardware, the manual test in [`docs/first-test-m720q.md`](docs/first-test-m720q.md)
checks the display, decoding and audio before any automation.

### Changing settings

All settings of the console are in `ansible/inventory/group_vars/moonlight_clients.yml`, and that file
overrides the role defaults. (`all.yml` next to it is for every host, `agent_hosts.yml` for the agents.) Change them there and run the playbook again. The most common ones:

| Setting | What it does |
| --- | --- |
| `kiosk_start_host`, `kiosk_start_app` | Console mode: which PC and which app (Steam Big Picture here). Empty host: Moonlight starts in its menu, as a plain kiosk |
| `kiosk_prefer_drm_renderer` | Draw the stream with the DRM plane renderer (`true`) or with EGL (`false`) |
| `kiosk_session` | `kms` (default, straight to the screen) or `cage` (a Wayland fallback) |
| `power_always_on` | `true`: the box never sleeps, whatever the sleep settings below say. `false`: they apply again |
| `power_pad_sleep_grace_sec` | How long the box waits after the controller is switched off (900 s) |
| `power_host_sleep_wait_sec` | How long the PC must stay silent before the box sleeps (10 s here) |
| `power_guide_sleep_enabled` | Home-button sleep on or off |
| `power_sound_on_boot`, `_on_wake`, `_on_sleep`, `_on_poweroff` | The short power beep on the internal speaker |

## How it works

```
power on → GRUB (hidden) → the MoonlightOS logo (Plymouth)
         → console: the logo with a loader while the box wakes the PC over the network
         → Moonlight Qt streams Steam Big Picture: Qt on DRM/KMS, VA-API hardware decoding, audio over HDMI
         → suspend: back to the loading screen, ready for the next wake
```

- Moonlight runs as an unprivileged user on the first text console, drawing straight to the screen
  through DRM/KMS. There is no X11, Wayland compositor or desktop environment.
- A small supervisor (`kiosk-console`) shows the loading screen, waits for the PC, starts the
  stream and decides when the menu is needed. If Moonlight keeps crashing, the screen falls back to
  a login prompt, and SSH stays up for repairs.
- **Moonlight Qt 6.2.0** is built with upstream's
  [Debian packaging recipe](https://github.com/cgutman/moonlight-packaging), against Debian's Qt
  6.8.2. The official AppImage has no DRM/EGLFS support, so a local build is the only way to draw
  directly on the screen. Two small MoonlightOS patches remove Moonlight's own screens and the mouse
  cursor while a stream starts. Details: [`docs/moonlight-qt-on-debian.md`](docs/moonlight-qt-on-debian.md).
- Sleep and wake use the controller's USB receiver: it changes its USB ID when the controller is
  switched on or off, and that wakes the box. Power events go to a Home Assistant webhook, which
  switches the TV and wakes or sleeps the PC.

The phases, acceptance criteria and the list of things that only the real hardware can prove are in
[`docs/implementation-plan.md`](docs/implementation-plan.md).

## For developers

### Repository layout

<details>
<summary>Show the layout</summary>

```
README.md
AGENTS.md                     instructions for coding agents (CLAUDE.md imports it)
openspec/                     specs (current behaviour) and changes (proposals, tasks); see docs/ai-workflow.md
.agents/skills/               agent skills shared by Codex, OpenCode and Claude Code (.claude/skills links here)
skills-lock.json              pinned sources of the installed third-party skills
.github/workflows/            CI: scripts/validate.sh with every tool installed
docs/
  architecture.md             Skylab: subsystems, lifecycles, ownership, integration contracts, names
  roadmap.md                  Skylab's phases S1 to S9: scope, dependencies, criteria, rollback
  agent-host.md               the account for AI agents: use, tools, network rules, limits, SSH, updates
  ai-workflow.md              how changes flow through agents: OpenSpec loop, review gates, skills
  implementation-plan.md      MoonlightOS: phases, acceptance criteria, idempotency check, [HW] register
  moonlight-qt-on-debian.md   why and how Moonlight is built, the MoonlightOS patches, upgrades
  first-test-m720q.md         step-by-step manual test on the M720q (phase 1, kept as a record)
  troubleshooting.md          diagnostic checklist (kiosk, display, VA-API, audio, controller, VLANs, sleep)
  home-assistant.md           power events to a Home Assistant webhook: contract and example automation
  dual-boot-host.md           a gaming PC that dual-boots Windows and Bazzite: Sunshine on Bazzite, pairing both
  acceptance-test-report.md   template for recording measurements
  images/                     pictures for the docs
packaging/moonlight-qt/patches/  MoonlightOS quilt patches to Moonlight Qt (quiet start app launch, no cursor)
scripts/
  build-moonlight-deb.sh      builds moonlight-qt_6.2.0-1moonlightos<N>_amd64.deb with upstream's
                              packaging recipe and the MoonlightOS patches
  validate.sh                 local checks (lint, syntax, templates, agent setup, addresses, OpenSpec)
  find-real-addresses.sh      the address check
  update-agent-tools.sh       new checksums after a tool version changed (role agent_host)
  make-power-sound.py         regenerates the power sound (original 4 kHz beep, standard-library Python)
  make-boot-logo.py           regenerates the boot logo (original crescent and wordmark, standard-library Python)
  make-loader-dot.py          regenerates the loading screen's dot (standard-library Python)
  make-tv-edid.py             makes a pinned TV EDID with a lower 4K60 pixel clock, for weak DP-to-HDMI links
artifacts/                    the built .deb goes here (ignored by Git)
ansible/
  site.yml                    base on every host, then for the group moonlight_clients:
                              hardware → boot → moonlight → kiosk → power,
                              and for the group agent_hosts: agent_host → t3code
  inventory/hosts.example.yml example inventory (documentation addresses only)
  inventory/group_vars/       shared settings (bitrate, session type, ALSA PCM, package checksum,
                              boot screen, power)
  roles/base/                 Debian 13 check, SSH (keys only, changes undo themselves), security
                              updates, persistent journal, quiet console
  roles/agent_host/           account for AI agents, its network rules, limits and tools
  roles/t3code/               T3 Code, which runs the agents, as a service of that account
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
  tests/                      offline tests: renders the templates and checks them (all but moonlight);
                              power-notify, kiosk-session, kiosk-console, pad-sleep, host-sleep,
                              moonlightos-splash and the Moonlight patches with stubs; which roles each
                              inventory group gets
```

</details>

### Checking changes locally

```sh
python -m pip install -r requirements-dev.txt   # once: the pinned versions CI uses
scripts/validate.sh                             # must end with "All local checks passed."
```

It runs:
- shell checks (`bash -n`, shellcheck) and yamllint;
- the agent setup check, and a check that no real IPv4 addresses are committed;
- `openspec validate`;
- `ansible-inventory`, `ansible-playbook --syntax-check` and ansible-lint;
- an offline render and check of all templates;
- the helper tests in `ansible/tests/`.

Tools that are not installed are skipped. CI runs the same script with all of them, at the pinned
versions.

### Working with AI agents

The repository is set up for any coding agent (Codex, Claude Code, OpenCode and others):
- shared instructions in [`AGENTS.md`](AGENTS.md);
- shared skills in `.agents/skills/`;
- spec-driven changes with [OpenSpec](https://openspec.dev/) in `openspec/`.

The flow and the human review gates are described in [`docs/ai-workflow.md`](docs/ai-workflow.md).

## Not included

- **Waking the box over the network.** The controller or the power button wakes it.
- **The Home Assistant automation itself.** It lives outside this repository; this repository only
  defines the events it receives.
- **HDR.** The UHD 630 cannot output it; it waits for newer hardware.
- **A custom installer image, MQTT, and LG remote control.**

Each of these would be a separate extension; see [`docs/implementation-plan.md`](docs/implementation-plan.md)
for the console and [`docs/roadmap.md`](docs/roadmap.md) for the platform.
