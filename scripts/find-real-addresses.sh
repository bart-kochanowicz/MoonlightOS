#!/usr/bin/env bash
# Prints file:line:address for every IPv4 address in the current Git checkout that must not be in the
# repository (AC-REPO-2). Tracked and new files, git-ignored ones excluded: the real inventory may hold
# real addresses. Used by scripts/validate.sh, tested by ansible/tests/test-find-real-addresses.py.
set -euo pipefail

# RFC 5737 documentation ranges used here, loopback, and the unspecified address, with or without prefix.
allowed='192\.0\.2\.[0-9]+(/[0-9]+)?|198\.51\.100\.[0-9]+(/[0-9]+)?|127(\.[0-9]+){3}(/[0-9]+)?|0\.0\.0\.0(/[0-9]+)?'
# Whole reserved blocks, for firewall rules: they say nothing about a real network.
allowed+='|10\.0\.0\.0/8|100\.64\.0\.0/10|169\.254\.0\.0/16|172\.16\.0\.0/12|192\.168\.0\.0/16|224\.0\.0\.0/4|240\.0\.0\.0/4'

# grep exits 1 when it finds nothing, which is fine here.
{ git grep --untracked -nIoE '([0-9]{1,3}\.){3}[0-9]{1,3}(/[0-9]+)?' -- . || [[ $? -eq 1 ]]; } |
    { grep -vE ":($allowed)\$" || [[ $? -eq 1 ]]; }
