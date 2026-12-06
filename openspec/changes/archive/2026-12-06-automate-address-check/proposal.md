# Proposal

## Why

`AGENTS.md` forbids real IP addresses in the repository, and AC-REPO-2 defines how to check it, but
the check is a manual `git grep`. Agents write most of the text in this repository now, so the rule
needs a deterministic check that fails validation, locally and in CI.

## What Changes

- `scripts/validate.sh` gets an address check. It fails when a tracked or new (not git-ignored) file
  contains an IPv4 address outside the allowed ranges, and lists each offending `file:line`.
- Allowed: the RFC 5737 documentation ranges the project uses (192.0.2.0/24, 198.51.100.0/24),
  plus loopback (127.0.0.0/8) and the unspecified address 0.0.0.0, which never identify a real host.
- The check runs in CI through the existing `validate` workflow. No new workflow is added.

Phase: **phase 0** (AC-REPO-2 in `docs/implementation-plan.md`).

Out of scope:

- Hostnames, user names, keys and secrets. They have no reliable pattern, and secret scanning is a
  separate tool decision.
- IPv6 addresses. None are used in the repository today.
- Rewriting history. The check only covers the current tree.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repository-validation`: `scripts/validate.sh` adds the address check to its desk checks, and the
  address rule is enforced by it instead of by a manual `git grep`.

## Impact

- `scripts/validate.sh`: one new step. It uses `git grep`, so it needs a Git checkout (CI and every
  local clone have one).
- `docs/implementation-plan.md`: AC-REPO-2 points to `scripts/validate.sh`.
- [HW] checks: none.
