#!/bin/bash
set -eu
cd "$(dirname "$0")"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
export AGENTOO_DEV_DIR=$t
reject(){ if ./agentctl "$@" 2>/dev/null; then exit 1; fi; }
reject remember premature
reject init ../bad
./agentctl init Atlas
reject init Other
./agentctl status | grep -Fx Atlas
./agentctl remember 'first boot'
./agentctl recall | grep -F 'first boot'
[[ $(stat -c %a "$t/notes") == 600 ]]
mkdir "$t/other"
AGENTOO_DEV_DIR=$t/other ./agentctl status | grep -Fx Uninitialized
reject bogus
unset AGENTOO_DEV_DIR
# Never access a real home during tests.
AGENTOO_DEV_DIR=$t/missing reject status
echo PASS
