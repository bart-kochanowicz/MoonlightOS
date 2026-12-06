# AI workflow

How work moves from an idea to a merged change in this repository, whichever coding agent does it.
The rules agents must always follow are in [`AGENTS.md`](../AGENTS.md); this page explains the process
and the tooling behind it.

## Principles

1. **Provider-neutral by construction.** Instructions live in `AGENTS.md`, skills in `.agents/skills/`,
   plans and specs in `openspec/`. All of it is plain Markdown in Git. Nothing depends on one vendor.
2. **Every stage ends with a committed artifact**, and the next stage starts by reading it. Git history
   is the audit trail: what was asked, what the agent proposed, who approved it.
3. **Humans own the judgment calls** at three gates: the proposal, the PR, and every [HW] result.
4. **Advisory text is backed by deterministic checks.** A skill or an `AGENTS.md` line can be ignored by
   a model; `scripts/validate.sh` and CI cannot. If a rule must always hold, add a check for it.

## What each agent reads

| Agent | Instructions | Skills | Invoke a skill by hand |
| --- | --- | --- | --- |
| Codex | `AGENTS.md` | `.agents/skills/` | `$openspec-propose` (or `/skills`) |
| OpenCode | `AGENTS.md` | `.agents/skills/` | `/openspec-propose` |
| Claude Code | `CLAUDE.md` → `@AGENTS.md` | `.claude/skills/` → symlinks into `.agents/skills/` | `/openspec-propose` |
| Other agents | `AGENTS.md` | `.agents/skills/` if supported, otherwise read the `SKILL.md` | — |

T3 Code runs any of these, so the same files apply there. Agents also load a skill on their own when
the task matches its description, except `grill-me` and `handoff`, which only run when you ask.

`scripts/validate.sh` checks that `CLAUDE.md` imports `AGENTS.md` and that every skill in
`.agents/skills/` has a working link in `.claude/skills/`.

## The loop

```
 idea ──▶ explore ──▶ propose ──▶ [gate 1: review proposal] ──▶ apply ──▶ verify ──▶ PR
                                                                                     │
  archive ◀── [gate 3: HW results recorded] ◀── merge ◀── [gate 2: human review] ◀────┘
```

| Stage | Skill | Artifact committed | Done when |
| --- | --- | --- | --- |
| Explore the idea | `openspec-explore`, `grill-me` | nothing, or notes in the change | You and the agent agree on the problem and the scope |
| Propose | `openspec-propose` | `openspec/changes/<name>/` with `proposal.md`, `design.md`, `tasks.md`, delta specs | `openspec validate <name> --strict` passes |
| **Gate 1** | — | your edits to the proposal | You approve it; ask for revisions with `openspec-update-change` |
| Apply | `openspec-apply-change` | code and docs, `tasks.md` boxes ticked | All [LOCAL] tasks are checked |
| Verify | — | — | `scripts/validate.sh` ends with `All local checks passed.` |
| **Gate 2** | — | PR | `validate` is green (the `protect-main` ruleset requires it) and a human approved; the agent merges only when the user explicitly asks |
| **Gate 3** | `diagnosing-bugs` when something fails | `docs/acceptance-test-report.md` | Every [HW] task has a recorded result |
| Archive | `openspec-archive-change` | `openspec/specs/` updated, change moved to `openspec/changes/archive/` | `openspec list` no longer shows it |

Small fixes (typos, a wrong path in a doc, a lint error) skip the loop: branch, fix, validate, PR.

### [HW] work

Most acceptance criteria need the M720q. Proposals and tasks mark each item [LOCAL] or [HW]
(enforced by `openspec/config.yaml`). The [LOCAL] part can be merged first; the change stays open
in `openspec/changes/` until the [HW] tasks are run on the machine and the results are in
`docs/acceptance-test-report.md`. Agents never tick a [HW] box on their own.

## Skills in this repository

| Skill | From | Use it to |
| --- | --- | --- |
| `openspec-explore` | OpenSpec | Think a problem through before proposing; writes no code |
| `openspec-propose` | OpenSpec | Create a change with proposal, delta specs, design and tasks |
| `openspec-update-change` | OpenSpec | Revise a change's artifacts after review |
| `openspec-apply-change` | OpenSpec | Implement a change task by task |
| `openspec-sync-specs` | OpenSpec | Merge a change's delta specs into `openspec/specs/` without archiving |
| `openspec-archive-change` | OpenSpec | Finish a change: merge specs, move it to the archive |
| `grill-me` / `grilling` | mattpocock/skills | Be interviewed until a plan has no open decisions |
| `diagnosing-bugs` | mattpocock/skills | Work a hard bug (stutter, no decode, no audio) with a feedback loop |
| `research` | mattpocock/skills | Check upstream facts against primary sources and cite them in `docs/` |
| `handoff` | mattpocock/skills | Hand an unfinished session to another agent or provider |
| `writing-for-agents` | mattpocock/skills | Edit `AGENTS.md` or write a new skill |

From mattpocock/skills, only skills that do not overlap OpenSpec and do not need an issue tracker
were taken. `to-spec`, `to-tickets`, `implement` and `code-review` duplicate the OpenSpec flow or
expect `setup-matt-pocock-skills` to configure a tracker; add them later if that changes.

## Switching providers mid-change

The change folder is the hand-off: `tasks.md` shows what is done, `design.md` what was decided.
A new agent on any provider resumes with `openspec-apply-change <name>`. For context that is not in
the artifacts (a half-finished investigation, a dead end), run `handoff` first and give the new session
the file it writes.

## Updating skills

Skills under `.agents/skills/` are generated; do not edit them by hand, because an update overwrites
the changes.

```sh
openspec update                     # refresh the openspec-* skills after upgrading the CLI
npx skills@latest update -p         # refresh skills recorded in skills-lock.json
npx skills@latest install           # restore them on a fresh clone (they are committed, so rarely needed)
npx skills@latest add mattpocock/skills --skill <name> -a claude-code -a codex -a opencode
```

Review the diff of every update before committing it; skills run with the agent's full permissions.
OpenSpec sends anonymous telemetry unless `DO_NOT_TRACK=1` is set or
`openspec config set telemetry.enabled false` was run.

## Adding a project skill

For knowledge that must be applied the same way every time (for example a checklist for a new
Ansible role), write `.agents/skills/<name>/SKILL.md` with `name` and `description` frontmatter, then
link it for Claude Code:

```sh
ln -s ../../.agents/skills/<name> .claude/skills/<name>
```

Use `writing-for-agents` while drafting it. If the rule must always hold, add a check to
`scripts/validate.sh` as well.
