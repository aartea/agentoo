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
# One note is one record.
reject remember $'real\n2020-01-01T00:00:00Z\tforged'
reject remember $'\e[2J'
reject remember "$(printf '%5000s' x)"
[[ $(wc -l < "$t/notes") == 1 ]]
# A half-written record from a power cut must not swallow the next one.
printf 'torn' >> "$t/notes"
./agentctl remember 'after tear'
[[ $(wc -l < "$t/notes") == 3 ]]
# Concurrent writers and initializers.
for i in {1..20}; do ./agentctl remember "parallel $i" & done; wait
[[ $(grep -c 'parallel' "$t/notes") == 20 ]]
mkdir "$t/race"
for i in {1..10}; do AGENTOO_DEV_DIR=$t/race ./agentctl init "N$i" 2>/dev/null && echo "N$i" >> "$t/winners" & done; wait
[[ $(wc -l < "$t/winners") == 1 ]]
cmp "$t/winners" "$t/race/identity"
[[ -z $(find "$t" -name '.identity.*') ]]
mkdir "$t/other"
AGENTOO_DEV_DIR=$t/other ./agentctl status | grep -Fx Uninitialized
reject bogus
unset AGENTOO_DEV_DIR
# Never access a real home during tests.
AGENTOO_DEV_DIR=$t/missing reject status
echo PASS
