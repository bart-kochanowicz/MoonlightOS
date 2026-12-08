#!/usr/bin/env bash
# Local checks that do not need the Lenovo:
#   YAML lint, Ansible syntax check, inventory parse, template rendering,
#   ansible-lint (if installed), shellcheck (if installed), bash -n,
#   agent setup (AGENTS.md, skill links), no real IP addresses (AC-REPO-2),
#   OpenSpec validation (if installed).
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

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "FAILED: run scripts/validate.sh from a Git checkout; the script and address checks use git" >&2
    exit 1
fi

# Every tracked or new (not ignored) file with a sh/bash shebang. Skills under .agents/ are
# installed by tools and are not ours to lint.
shell_scripts=()
while IFS= read -r -d '' file; do
    [[ -f $file ]] || continue
    if head -n 1 "$file" | grep -qE '^#!.*(/|env )(ba)?sh( |$)'; then
        shell_scripts+=("$file")
    fi
done < <(git ls-files -z --cached --others --exclude-standard -- . ':!:.agents/')
if [[ ${#shell_scripts[@]} -eq 0 ]]; then
    echo "FAILED: no shell scripts found; the discovery in scripts/validate.sh is broken" >&2
    exit 1
fi

step "bash -n (${#shell_scripts[@]} scripts)"
for script in "${shell_scripts[@]}"; do
    bash -n "$script" || fail "bash -n $script"
done

# Every tracked or new (not ignored) file with a python shebang, found the same way.
python_scripts=()
while IFS= read -r -d '' file; do
    [[ -f $file ]] || continue
    if head -n 1 "$file" | grep -qE '^#!.*(/|env )python3?( |$)'; then
        python_scripts+=("$file")
    fi
done < <(git ls-files -z --cached --others --exclude-standard -- . ':!:.agents/')

step "python3 -m py_compile (${#python_scripts[@]} scripts)"
pycache_dir="$(mktemp -d)"
for script in "${python_scripts[@]}"; do
    echo "$script"
    PYTHONPYCACHEPREFIX="$pycache_dir" python3 -m py_compile "$script" || fail "py_compile $script"
done
rm -rf "$pycache_dir"

# Helper tests against local listeners on 127.0.0.1 (unittest, standard library only).
step "helper tests (ansible/tests/test-*.py)"
for test_script in ansible/tests/test-*.py; do
    [[ -f $test_script ]] || continue
    echo "$test_script"
    if test_output="$(PYTHONDONTWRITEBYTECODE=1 python3 "$test_script" 2>&1)"; then
        printf '%s\n' "$test_output" | tail -n 3
    else
        printf '%s\n' "$test_output"
        fail "$test_script"
    fi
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

step "no real IP addresses (AC-REPO-2)"
# Tracked and new files, git-ignored ones excluded (the real inventory may hold real addresses).
# Allowed: RFC 5737 documentation ranges used here, loopback, and the unspecified address.
allowed_addresses=':(192\.0\.2\.[0-9]+|198\.51\.100\.[0-9]+|127(\.[0-9]+){3}|0\.0\.0\.0)$'
address_hits="$(git grep --untracked -nIoE '([0-9]{1,3}\.){3}[0-9]{1,3}' -- . | grep -vE "$allowed_addresses" || true)"
if [[ -n $address_hits ]]; then
    printf '%s\n' "$address_hits" >&2
    fail "real IP addresses found (file:line:address above); use 192.0.2.0/24 or 198.51.100.0/24 in examples"
fi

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

step "power event URL kept out of the output (check mode, --diff)"
if secret_output="$(ansible-playbook -i localhost, -c local --check --diff tests/power-events-secret.yml 2>&1)"; then
    if grep -q 'secret-id-must-not-be-shown' <<<"$secret_output"; then
        printf '%s\n' "$secret_output"
        fail "the power event URL appears in the Ansible output"
    else
        echo "URL not shown"
    fi
else
    printf '%s\n' "$secret_output"
    fail "tests/power-events-secret.yml"
fi

step "ansible-lint"
if have ansible-lint; then
    ansible-lint site.yml tests/render-templates.yml || fail ansible-lint
else
    echo "skipped: ansible-lint not installed (pip install -r requirements-dev.txt)"
fi

if [[ $failures -gt 0 ]]; then
    printf '\n%d check(s) failed.\n' "$failures"
    exit 1
fi
printf '\nAll local checks passed.\n'
