# Home Assistant: TV and host with the client

The client can tell Home Assistant when it wakes and before it sleeps, and it can switch the TV on
itself. With an automation like the one below, switching the controller on gives this chain:

1. The client wakes and sends a Wake-on-LAN broadcast for the TV on its own network.
2. It sends a `wake` event to a Home Assistant webhook.
3. Home Assistant wakes the Sunshine host and switches the TV to the client's HDMI input.
4. When the client goes to sleep, it sends a `sleep` event, and Home Assistant can switch the TV off.

The client does the TV's magic packet because a broadcast stays inside one network: from Home
Assistant on another VLAN it would not reach the TV. The Sunshine host is usually on another VLAN
too, so Home Assistant (or a relay) on the host's network wakes it, by a unicast packet.

Role: `power` (helper `power-notify`, units `moonlightos-power-events*.service`). Spec:
`openspec/specs/power-events/`.

## Contract

| | |
| --- | --- |
| Method and URL | `POST` to `power_events_url`, for example `https://ha.example.com/api/webhook/<id>` |
| Body | `{"event": "wake"}` or `{"event": "sleep"}`, `Content-Type: application/json` |
| Accepted | any 2xx answer. A redirect, any other status or a network error is a failure |
| TLS | verified against the system certificate store. No option to skip it |
| `wake` | after every resume (controller, power button, any other wake) and once per boot, once the network is up. Retried every 2 s, 3 s per attempt, for `power_events_retry_sec` (60 s), and stops at the first 2xx |
| `sleep` | before every suspend, hibernate or hybrid sleep, and before power-off or halt. One attempt with a 2 s timeout. Never on a reboot |
| TV packet | magic packet for `power_events_tv_mac` to the limited broadcast address, UDP port 9, three times 1 s apart, before the `wake` event |

Home Assistant answers a webhook call with `200` even when no automation listens to the ID, so a 2xx
means "delivered". Whether the automation ran shows in its trace.

A failed event never stops a power transition. A suspend waits at most 3 s for the `sleep` event.

## Settings

The URL holds the webhook ID, which is the webhook's only credential: keep it out of Git. Put it,
and the TV's MAC, in `ansible/inventory/host_vars/<client>.yml` (ignored by Git):

```yaml
power_events_url: "https://ha.example.com/api/webhook/<id>"
power_events_tv_mac: "02:00:00:00:00:00"
```

| Setting | Default | Meaning |
| --- | --- | --- |
| `power_events_url` | `""` | webhook URL. Empty: no events |
| `power_events_on_wake` / `power_events_on_sleep` | `true` | send that event (in `group_vars`) |
| `power_events_retry_sec` | `60` | how long the `wake` event is retried after a resume (at least 5) |
| `power_events_tv_mac` | `""` | TV's MAC for the magic packet. Empty: no packet |

On the client the URL is in `/etc/moonlightos/power-events.url` (root, 0600). The units read it as
a systemd credential, so it is not in `systemctl show`, the process list or the journal; log lines
name the host only. The playbook does not print it.

To turn everything off, empty both values and re-run the playbook: the units and the URL file are
removed.

## Prerequisites

- **TV:** network wake on. LG webOS: "Turn on via Wi-Fi" (or "Mobile TV On", depending on the
  model and menu). A TV on Wi-Fi needs its Wi-Fi MAC, a wired TV its Ethernet MAC. Some models
  ignore Wake-on-LAN from deep standby; check that it works with any WoL tool first.
- **Network:** the client must reach Home Assistant over HTTPS. The TV must be on the client's
  network for the broadcast to reach it.
- **Sunshine host:** Wake-on-LAN on in the BIOS and the network driver. A host on another VLAN is
  woken by a unicast packet, which only arrives after a long sleep if the gateway can still resolve
  the host's address. On Windows that needs ARP offload on the network adapter
  (`Set-NetAdapterPowerManagement -ArpOffload Enabled`). Test it after the host has slept for at
  least 30 minutes.
- **Home Assistant:** the `webostv` integration for the TV, and a Wake on LAN button or the
  `wake_on_lan.send_magic_packet` action for the host.

## Example automation

A package for Home Assistant, with placeholders: `media_player.lg_tv`, the source name `HDMI 1`, and
`button.sunshine_host_wake_on_lan`. Generate the ID with `openssl rand -hex 32` and keep it in
`secrets.yaml`.

```yaml
automation moonlight_client:
  - id: moonlight_client_power
    alias: Moonlight client power
    # A sleep stops a wake that is still waiting for the TV.
    mode: restart
    triggers:
      - trigger: webhook
        webhook_id: !secret moonlight_client_webhook_id
        allowed_methods: [POST]
        local_only: true
    variables:
      tv: media_player.lg_tv
      tv_source: HDMI 1
      event: "{{ (trigger.json | default({})).event | default('') }}"
    actions:
      - choose:
          - conditions: "{{ event == 'wake' }}"
            sequence:
              # The host takes longest, so first. The client already sent the TV's packet.
              - action: button.press
                target:
                  entity_id: button.sunshine_host_wake_on_lan
                continue_on_error: true
              - wait_template: "{{ states(tv) not in ['off', 'unavailable', 'unknown'] }}"
                timeout: "00:01:30"
                continue_on_timeout: false
              - action: media_player.select_source
                target:
                  entity_id: "{{ tv }}"
                data:
                  source: "{{ tv_source }}"
          - conditions: "{{ event == 'sleep' }}"
            sequence:
              # Only if the TV still shows the client, so a TV in use for something else stays on.
              - if: "{{ is_state_attr(tv, 'source', tv_source) }}"
                then:
                  - action: media_player.turn_off
                    target:
                      entity_id: "{{ tv }}"
```

`local_only` accepts calls from private addresses only. Right after it switches on, the TV may
ignore the first input switch; repeating `select_source` once after a few seconds helps.

`tv_source` must be the input's name as the TV reports it (the `source` attribute of the media
player). Renaming the input on the TV (for example from `HDMI 3` to `MoonlightOS`) changes it, and
with an old name the TV is neither switched on wake nor turned off on sleep.

In console mode (`kiosk_start_host_mac` set) the client wakes the host itself before it streams, so
the host's Wake-on-LAN button in the automation is a second packet only; it does no harm.

### Optional: the PC sleeps with the client

The client cannot put a Windows PC to sleep. Home Assistant can, through an agent on the PC that
offers a sleep button and a last-input sensor (HASS.Agent: a `Sleep` button and a `LastActive`
sensor, both over MQTT). In the `sleep` branch, after the TV:

```yaml
              # Only when nobody used the PC since the client went to sleep (someone may sit at it).
              - delay: 15
              - if: >-
                  {{ states('sensor.sunshine_host_lastactive') in ['unavailable', 'unknown'] or
                     as_datetime(states('sensor.sunshine_host_lastactive')) <
                     now() - timedelta(seconds=20) }}
                then:
                  - action: button.press
                    target:
                      entity_id: button.sunshine_host_sleep
```

A PC that is already off or asleep reports `unavailable`, and the press then does nothing. The
reverse direction, "Sleep" in Big Picture putting the client to sleep, needs no Home Assistant: the
client notices the lost stream itself (`power_host_sleep_wait_sec`, README).

## Check it

On the client:

```sh
journalctl -b -t moonlightos-power-events        # this boot: tv, wake (and the attempt count)
journalctl -b -1 -t moonlightos-power-events     # the sleep event before the last suspend or power-off
systemctl list-units 'moonlightos-power-events*' --all
sudo systemctl start moonlightos-power-events-resume.service   # tv and wake by hand
```

In Home Assistant: Settings → Automations → the automation → Traces. More in
`docs/troubleshooting.md`, "TV or host does not wake with the client".
