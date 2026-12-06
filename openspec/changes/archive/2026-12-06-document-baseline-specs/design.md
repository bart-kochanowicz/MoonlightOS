# Design

## Context

See proposal.md for the motivation. The sources are the Ansible roles and their defaults,
`ansible/inventory/group_vars/moonlight_clients.yml`, the helper scripts in
`ansible/roles/kiosk/files/`, `scripts/`, and `docs/implementation-plan.md`. When code and docs
disagree, the specs follow the code and the disagreement is listed under Findings.

## Goals / Non-Goals

**Goals:**

- Specs that describe behaviour someone can observe on the client or in the repository: a unit
  running as a given user, a file present, a command's output. Variable names and task layout are
  left out.
- Every requirement traceable to an AC-* or HW-* ID where one exists.

**Non-Goals:**

- Specifying values phase 1 has not measured yet beyond "this is the current default".
- Replacing `docs/implementation-plan.md`. It keeps the procedures, targets and the HW register. The
  specs state the contract and point to the IDs.

## Decisions

**One change with only ADDED deltas, archived right after review.** The behaviour already exists, so
the change has no implementation step. "Apply" means checking each requirement against the code and
fixing the spec wherever it is wrong. Alternative: write `openspec/specs/` directly, outside a change.
Rejected because then no proposal goes through review, and gate 1 is the point of the workflow.

**Seven capabilities, cut at the boundaries the next changes will touch.** Phase 1 results change
`client-hardware` (ALSA PCM), `kiosk-session` (renderer, session type, connector) and
`stream-settings` (bitrate). Phase 3 will add to `remote-maintenance` and probably a new power
capability. Alternative: one spec per Ansible role. Rejected because roles are implementation
(`stream-settings` lives in the kiosk role) and would tie specs to the code layout.

**[LOCAL]/[HW] tag and IDs in the requirement text.** For example
`The kiosk SHALL ... [HW] (AC-KIOSK-USER, HW-08)`. OpenSpec has no field for this, and text in the
requirement survives archive and shows in `openspec show`. Alternative: a separate table. Rejected
because it would drift from the requirements.

**[HW] requirements are written as intent.** A spec says what the system must do, and the HW register
says whether that has been seen on the machine. So a requirement such as "the menu appears at
3840x2160@60" belongs in the spec now, while HW-01 stays `open`.

## Risks / Trade-offs

- [A spec claims more than the code does] → task group 2 checks each requirement against the file
  that implements it, before archive.
- [Phase 1 measurements contradict a requirement] → expected. Fix it with a MODIFIED delta in the
  change that adopts the measured value, not by editing the baseline.
- [Specs and `docs/implementation-plan.md` drift apart] → the specs cite IDs and do not copy
  procedures or targets. A change that alters a target updates both in the same PR.

## Findings for follow-up changes

These came up while reading the code. They are out of scope here and are recorded so they don't get
lost:

- AC-REPO-2 (no real addresses in the repository) is a manual `git grep`. `scripts/validate.sh` does
  not check it, so nothing enforces the rule in `AGENTS.md`. Candidate change: add the grep to
  `validate.sh`.
- `roles/base` sets `kernel.printk = 3 4 1 3` with the comment "Only errors and worse reach the
  console". A console log level of 3 prints only levels 0 to 2 (emergency, alert, critical), so
  errors are hidden too. The quieter behaviour suits the kiosk; the comment should be fixed, and the
  spec describes the real behaviour.
- Some defaults are set twice, in the role and in `group_vars/moonlight_clients.yml`
  (`kiosk_moonlight_bitrate_kbps`, `hardware_alsa_hdmi_pcm`, `kiosk_session`, the EGLFS output). The
  group_vars values win. That works, but phase 1 values must be written to group_vars or host_vars,
  never only to role defaults.
