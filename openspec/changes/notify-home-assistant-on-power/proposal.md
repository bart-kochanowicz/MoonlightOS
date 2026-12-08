# Proposal

## Why

The client now wakes when the controller is switched on and sleeps on a Home-button hold, with a
power sound. To get from "pad on" to "playing", the user still has to switch on the TV, pick its HDMI
input and wake the Sunshine host by hand. A console does this with one button. The pieces outside the
client (the LG TV through the webOS API, Wake-on-LAN of the host on another VLAN) are best handled by
Home Assistant, which already controls the TV. What is missing is the client telling Home Assistant
when it wakes and when it goes to sleep. This change adds that signal. It can also wake the TV itself,
because the client and the TV share one network.

## What Changes

- **Power events to a webhook**: after every resume and once at boot, the client sends
  `{"event": "wake"}` to a configured URL (a Home Assistant webhook). Before every suspend and before
  power-off it sends `{"event": "sleep"}`. The wake event retries until the network is back after a
  resume. The sleep event is a single short attempt. Neither one ever blocks or fails a power
  transition, and a reboot sends nothing (like the power sound).
- **Wake the TV from the client**: when a TV MAC address is configured, the client sends a
  Wake-on-LAN magic packet to it on its own network after every resume and at boot, as soon as the
  link is up. This is the only way the TV gets switched on. Home Assistant runs on another VLAN,
  and the gateway forwards neither its broadcast nor a directed broadcast into the Home network
  (homelab review, 2026-12-07). Home Assistant then picks the HDMI input once the TV is on.
- The webhook URL contains the webhook ID, which works like a password. It lives only in
  `host_vars` (git-ignored), is written to a root-only file on the client, and is kept out of Ansible
  output.
- Settings in the `power` role and `group_vars`: the URL (empty means off), the event switches for
  wake and sleep, the TV MAC (empty means off), and the retry window after resume.
- A new doc, `docs/home-assistant.md`, describes the contract (URL, method, payload, timing) and gives
  an example automation with placeholders. The automation itself is kept in the user's Home Assistant
  configuration, outside this repository.
- New acceptance criteria AC-POWER-NOTIFY and AC-POWER-TV-WAKE, and the end-to-end AC-POWER-CHAIN, in
  `docs/implementation-plan.md`, plus [HW] register entries for the TV's response to a magic packet
  and for the network link time after resume.

Phase: **phase 3** (power and TV control) in `docs/implementation-plan.md`, items 3 and 4.

Out of scope:

- The Home Assistant automation itself (turning on the TV, picking the input, Wake-on-LAN of the
  Sunshine host, switching the TV off on sleep). It lives in the Home Assistant configuration, and
  this repository only documents the contract.
- Wake-on-LAN of the Sunshine host from the client: the host is on another VLAN, so a broadcast from
  the client does not reach it.
- Controlling the TV directly from the client (webOS API, pairing keys) or over HDMI-CEC, which the DP
  to HDMI adapter does not carry.
- Waking the client itself over LAN (`ethtool wol`), and starting a stream straight away after wake.
- MQTT or other transports; Home Assistant's webhook trigger needs no broker or account on the client.

## Capabilities

### New Capabilities

- `power-events`: the client announces its power transitions (wake, sleep) to the home network: a
  webhook call to a home automation system and, optionally, a Wake-on-LAN packet for the TV.

### Modified Capabilities

None. The power transitions this hooks into are specified in `power-control` and `power-sounds`.
This change adds units beside theirs and changes none of their requirements.

## Impact

- `ansible/roles/power/`: one helper (`power-notify`, Python standard library: HTTP POST and magic
  packet), three units (wake after resume, sleep before suspend, and one that is active while the
  system runs, sending wake at boot and sleep at power-off), a root-only settings file, and
  validation asserts. `ansible/inventory/group_vars/moonlight_clients.yml` (switches, no URL),
  `host_vars` example in the docs, the render test.
- No new packages: `python3` is already on the client for Ansible and `pad-guide`.
- `README.md`, `docs/home-assistant.md` (new), `docs/implementation-plan.md`,
  `docs/troubleshooting.md`.
- Network: the client needs HTTPS to Home Assistant, and the TV must accept a magic packet ("Turn on
  via Wi-Fi/LAN"). Both are outside this repository and are documented as prerequisites.
- [HW] checks: the wake event reaches Home Assistant after a pad wake, a power-button wake and a cold
  boot, and the sleep event before pad sleep, a Home-hold sleep, `systemctl suspend` and power-off.
  No event on reboot. The TV switches on from the magic packet. With Home Assistant unreachable,
  suspend and resume are not delayed beyond the limits. End to end: pad on, then the menu on the TV
  on the right input with the host online. The second playbook run reports `changed=0`.
