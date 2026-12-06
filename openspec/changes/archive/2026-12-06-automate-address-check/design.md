# Design

## Context

See proposal.md for the motivation. `scripts/validate.sh` already collects failures and keeps going,
so a new step only has to call `fail` once per problem it finds.

## Goals / Non-Goals

**Goals:**

- Catch a real IPv4 address before it reaches a commit, with a message that names the file and line.

**Non-Goals:**

- A general secret scanner.

## Decisions

**`git grep --untracked` over a plain `grep -r`.** It covers committed files and new files that are
not yet staged, and it skips git-ignored paths such as `ansible/inventory/hosts.yml`, `.build/` and
installed collections. Those are allowed to hold real addresses and never reach the repository.
Alternative: `grep -r` with a list of excluded directories. Rejected because it duplicates
`.gitignore` and drifts from it.

**Match dotted quads on word boundaries, then filter by prefix.** The pattern
`\b([0-9]{1,3}\.){3}[0-9]{1,3}\b` finds candidates. Matches that start with `192.0.2.`,
`198.51.100.`, `127.` or equal `0.0.0.0` are allowed. Anything else fails, including four-part version
strings. That is deliberate: none exist today, and a false positive is cheaper
than a leaked address. Alternative: validate octets ≤ 255. Rejected because it adds complexity
without changing today's result.

**No exclusions for vendored skills in `.agents/skills/`.** They are committed and published with
the repository, so the rule applies to them. If a skill update adds an address, the person updating
it decides what to do.

## Risks / Trade-offs

- [A legitimate non-address dotted quad appears, for example a four-part version] → the check fails
  with the file and line; change the text, or extend the allowed prefixes in the same PR with a reason.
- [Binary files] → `git grep -I` skips them.
