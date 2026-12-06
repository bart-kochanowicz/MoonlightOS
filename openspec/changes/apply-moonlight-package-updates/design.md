# Design

## Context

See proposal.md. The moonlight role copies the `.deb` to `/var/cache/moonlightos/` (the copy reports a
change only when the content differs) and installs it with `apt deb:`, which compares versions only.
The kiosk role owns the `Restart kiosk` handler, which skips the restart in maintenance mode, and
flushes handlers before it starts the kiosk.

## Goals / Non-Goals

**Goals:**

- The binary the kiosk runs always matches the package whose checksum is in the inventory.

**Non-Goals:**

- Detecting a binary changed on the client by hand.

## Decisions

**Reinstall from a handler notified by the copy task.** The copy task notifies
`Reinstall Moonlight package`, which runs `apt-get install --reinstall` only if the `apt deb:` task did
not already install it in the same run (fresh install or new version). A plain task conditioned on
`moonlight_deb_copy is changed` would do the same, but ansible-lint's production profile flags that
pattern (`no-handler`), and a handler states the intent: act on a change.

**Notify the kiosk role's `Restart kiosk` handler.** Handler names are play-wide, and roles run in the
order base, hardware, moonlight, kiosk, so the moonlight handlers run before `Restart kiosk` when the
kiosk role flushes handlers. The kiosk restarts once even if both the package and the kiosk
configuration changed. Alternative: a separate restart in the moonlight role. Rejected because it could
restart twice, and it would duplicate the maintenance-mode check.

## Risks / Trade-offs

- [The moonlight role is run alone with `--tags moonlight`] → the kiosk role's handler still exists in
  the play and runs at the end of the play, so the restart still happens.
- [`apt-get install --reinstall` in check mode] → the handler is a command and is skipped in check mode;
  the existing note that check mode needs one real run first still applies.
