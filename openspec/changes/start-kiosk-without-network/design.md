# Design

## Context

See proposal.md for the motivation. Debian 13 with the installer's ifupdown setup reaches
`network-online.target` through `ifupdown-wait-online.service`, which waits for configured interfaces
up to a timeout. Moonlight polls manually added hosts by address and discovers others over mDNS.

## Goals / Non-Goals

**Goals:**

- The menu appears on the TV at the same time whether or not the network is up.

**Non-Goals:**

- Changing how or when the network comes up.

## Decisions

**Drop both `Wants=` and `After=network-online.target`.** Without `Wants=`, `After=` only orders the
kiosk if something else pulls the target in, so keeping it alone would be unpredictable. Alternatives:

- Keep the dependency and shorten the wait-online timeout. Rejected: still delays the menu, and changes
  a system-wide setting for one unit's benefit.
- `After=network.target` only. Rejected as unnecessary: Moonlight does not open sockets at start that
  need a configured interface.

**Verify host discovery after a late link on the hardware.** Manually added hosts (the VLAN case, via
`moonlightos-pair`) are polled by address, so they come back on their own. mDNS discovery started before
the interface had an address may not notice the interface later. That is checked by the [HW] task. If it
fails, the fallback is the manual host route, which the cross-VLAN setup already needs, and the result
is recorded in the HW register.

## Risks / Trade-offs

- [mDNS discovery does not recover after a late link] → manual hosts still work; record it, and if a
  same-VLAN host must be discovered, open a follow-up to restart discovery on link-up.
- [Moonlight logs connection errors while the network is down] → harmless; it keeps polling.
