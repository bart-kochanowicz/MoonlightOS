#!/usr/bin/env bash
# Writes the checksums of the agent user's tools after a version changed in
# ansible/roles/agent_host/files/aqua.yaml. Needs aqua and network access; review the diff.
#
#   scripts/update-agent-tools.sh
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/../ansible/roles/agent_host/files"
aqua --config aqua.yaml update-checksum --prune
