#!/usr/bin/env bash
# Local checks that do not need the Lenovo:
#   YAML lint, Ansible syntax check, inventory parse, template rendering,
#   ansible-lint (if installed), shellcheck (if installed), bash -n,
#   agent setup (AGENTS.md, skill links), OpenSpec validation (if installed).
#
#   scripts/validate.sh
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

failures=0
step() { printf '\n==> %s\n' "$*"; }
fail() { echo "FAILED: $*" >&2; failures=$((failures + 1)); }
# A tool counts as installed only if it runs (version-manager shims can exist without the tool).
have() { command -v "$1" >/dev/null 2>&1 && "$1" --version >/dev/null 2>&1; }

shell_scripts=(
    scripts/build-moonlight-deb.sh
    scripts/validate.sh
    ansible/roles/kiosk/files/kiosk-session
    ansible/roles/kiosk/files/moonlightos-maintenance
    ansible/roles/kiosk/files/moonlightos-pair
    ansible/roles/kiosk/files/moonlightos-diag
)

step "bash -n"
for script in "${shell_scripts[@]}"; do
    bash -n "$script" || fail "bash -n $script"
done

step "shellcheck"
if have shellcheck; then
    shellcheck -x "${shell_scripts[@]}" || fail shellcheck
else
    echo "skipped: shellcheck not installed"
fi

step "yamllint"
if have yamllint; then
    yamllint -s . || fail yamllint
else
    echo "skipped: yamllint not installed"
fi

step "agent setup (AGENTS.md, CLAUDE.md, skills)"
[[ -s AGENTS.md ]] || fail "AGENTS.md is missing or empty"
grep -qx '@AGENTS.md' CLAUDE.md 2>/dev/null || fail "CLAUDE.md must import AGENTS.md with a line '@AGENTS.md'"
for skill_dir in .agents/skills/*/; do
    name="$(basename "$skill_dir")"
    [[ -f "$skill_dir/SKILL.md" ]] || fail "$skill_dir has no SKILL.md"
    link=".claude/skills/$name"
    if [[ ! -L "$link" ]]; then
        fail "$link missing: ln -s ../../.agents/skills/$name $link"
    elif [[ "$(cd "$link" && pwd -P)" != "$(cd "$skill_dir" && pwd -P)" ]]; then
        fail "$link does not point to $skill_dir"
    fi
done
for link in .claude/skills/*; do
    [[ -e "$link" ]] || fail "$link is a broken link"
done

step "openspec validate"
if have openspec; then
    DO_NOT_TRACK=1 openspec validate --all --strict --no-interactive || fail "openspec validate"
else
    echo "skipped: openspec not installed (see docs/ai-workflow.md)"
fi

cd ansible
export ANSIBLE_CONFIG="$PWD/ansible.cfg"
inventory=inventory/hosts.example.yml

step "ansible-inventory (example inventory)"
ansible-inventory -i "$inventory" --graph || fail ansible-inventory

step "ansible-playbook --syntax-check"
ansible-playbook -i "$inventory" site.yml --syntax-check || fail "syntax-check"

step "render templates for both session types"
ansible-playbook -i localhost, -c local tests/render-templates.yml || fail "render templates"

step "ansible-lint"
if have ansible-lint; then
    ansible-lint site.yml tests/render-templates.yml || fail ansible-lint
else
    echo "skipped: ansible-lint not installed (pip install ansible-lint)"
fi

if [[ $failures -gt 0 ]]; then
    printf '\n%d check(s) failed.\n' "$failures"
    exit 1
fi
printf '\nAll local checks passed.\n'
