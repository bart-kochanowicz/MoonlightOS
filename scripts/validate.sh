#!/usr/bin/env bash
# Local checks that do not need the Lenovo:
#   YAML lint, Ansible syntax check, inventory parse, template rendering,
#   ansible-lint (if installed), shellcheck (if installed), bash -n.
#
#   scripts/validate.sh
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$repo_root"

failures=0
step() { printf '\n==> %s\n' "$*"; }
fail() { echo "FAILED: $*" >&2; failures=$((failures + 1)); }
have() { command -v "$1" >/dev/null 2>&1; }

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
