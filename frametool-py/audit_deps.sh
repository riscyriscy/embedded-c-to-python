#!/bin/sh
# Audit the versions that uv.lock pins, then show what a finding looks like.
# Run from the frametool-py folder: sh audit_deps.sh
set -eu
work=$(mktemp -d)
uv export --quiet --no-emit-project --no-annotate --all-extras --all-groups \
    -o "$work/requirements.txt"
echo "$ pip-audit on the locked set of frametool ($(grep -c '==' "$work/requirements.txt") pins)"
status=0
uvx pip-audit -r "$work/requirements.txt" --disable-pip 2>&1 || status=$?
echo "exit status $status"
echo "pyyaml==5.3.1" | uv pip compile - --generate-hashes --no-annotate \
    --python-version 3.9 --quiet -o "$work/old.txt"
echo "$ pip-audit on one old pin"
status=0
uvx pip-audit -r "$work/old.txt" --disable-pip 2>&1 || status=$?
echo "exit status $status"
