#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Copyright 2027 Aaron Artea
# agentctl alone, in temporary directories. Run as an ordinary user.
set -eu
cd "$(dirname "$0")"
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
export AGENTOO_DEV_DIR=$t
# Fails unless the command fails cleanly, without a Python traceback.
reject(){
  if ./agentctl "$@" 2>"$t/err"; then echo "not rejected: $*" >&2; exit 1; fi
  if grep Traceback "$t/err"; then exit 1; fi
}
field(){ python3 -c 'import json,sys; m=json.load(open(sys.argv[1]))
for k in sys.argv[2].split("."): m=m[k]
print(m)' "$1/identity.json" "$2"; }
v4='^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'

echo '-- identity'
reject remember premature
reject init ../bad
reject init $'Atlas\n'
reject init
./agentctl init Atlas
cp "$t/identity.json" "$t/original"
reject init Other
./agentctl status | grep -Fx Atlas
[[ $(field "$t" id) =~ $v4 && $(field "$t" schema_version) == 1 && $(field "$t" name) == Atlas ]]
[[ $(field "$t" lineage.origin) == created && $(field "$t" lineage.parent) == None ]]
./agentctl status | grep -Fx "id $(field "$t" id)"
# Portable: nothing in the manifest describes the system or disk it was made on.
[[ $(python3 -c 'import json,sys; print(*json.load(open(sys.argv[1])))' "$t/identity.json") == 'schema_version id name created_at lineage' ]]
[[ $(stat -c %a "$t/identity.json") == 600 && ! -e $t/identity ]]

echo '-- memory'
./agentctl remember 'first boot'
./agentctl recall | grep -F 'first boot'
[[ $(stat -c %a "$t/notes") == 600 ]]
# One note is one record.
reject remember $'real\n2020-01-01T00:00:00Z\tforged'
reject remember $'\e[2J'
reject remember $'\xc2\x9b2J'
reject remember $'\xff'
reject remember "$(printf '%5000s' x)"
reject remember unquoted words
reject remember ''
./agentctl remember 'naïve 日本語 "quoted"'
./agentctl recall | grep -F 'naïve 日本語 "quoted"'
[[ $(wc -l < "$t/notes") == 2 ]]
# A half-written record from a power cut must not swallow the next one.
printf 'torn' >> "$t/notes"
./agentctl remember 'after tear'
[[ $(wc -l < "$t/notes") == 4 ]]

echo '-- concurrency'
for i in {1..20}; do ./agentctl remember "parallel $i" & done; wait
[[ $(grep -c 'parallel' "$t/notes") == 20 ]]
mkdir "$t/race"
for i in {1..10}; do { AGENTOO_DEV_DIR=$t/race ./agentctl init "N$i" 2>/dev/null && echo "N$i" >> "$t/winners"; } & done; wait
[[ $(wc -l < "$t/winners") == 1 && $(cat "$t/winners") == "$(field "$t/race" name)" ]]

echo '-- legacy upgrade'
old=$t/old; mkdir "$old"; echo Atlas > "$old/identity"
printf '2026-12-31T00:00:00Z\told note\n' > "$old/notes"
for i in {1..10}; do AGENTOO_DEV_DIR=$old ./agentctl status > "$t/up.$i" & done; wait
[[ $(cat "$t"/up.* | grep -c '^id ') == 10 && $(cat "$t"/up.* | grep '^id ' | sort -u | wc -l) == 1 ]]
[[ $(field "$old" name) == Atlas && $(field "$old" id) =~ $v4 && $(field "$old" lineage.origin) == legacy ]]
[[ $(cat "$old/identity") == Atlas ]]   # still readable by an older image
AGENTOO_DEV_DIR=$old ./agentctl recall | grep -F 'old note'
AGENTOO_DEV_DIR=$old reject init Other
# init straight on a legacy disk must upgrade it, not replace it.
old2=$t/old2; mkdir "$old2"; echo Atlas > "$old2/identity"
AGENTOO_DEV_DIR=$old2 reject init Other
[[ $(field "$old2" name) == Atlas ]]
# The first prototype could leave an empty identity; that disk is usable again.
old3=$t/old3; mkdir "$old3"; : > "$old3/identity"
AGENTOO_DEV_DIR=$old3 ./agentctl status | grep -Fx Uninitialized
AGENTOO_DEV_DIR=$old3 ./agentctl init Atlas
old4=$t/old4; mkdir "$old4"; echo '../evil' > "$old4/identity"
AGENTOO_DEV_DIR=$old4 reject status
AGENTOO_DEV_DIR=$old4 reject init Other
[[ ! -e $old4/identity.json ]]

echo '-- portability and damage'
p=$t/port; mkdir "$p"; export AGENTOO_DEV_DIR=$p
# Restoring or moving the manifest keeps the identity.
cp "$t/original" "$p/identity.json"
./agentctl status | grep -Fx "id $(field "$t" id)"
variant(){ python3 -c 'import json,sys; m=json.load(open(sys.argv[1])); exec(sys.argv[3]); json.dump(m,open(sys.argv[2],"w"))' "$t/original" "$p/identity.json" "$1"; }
# A clone made by a future tool: new id, recorded parent, fields this version does not know.
variant 'import uuid; m["lineage"]={"origin":"cloned","parent":m["id"],"x":1}; m["id"]=str(uuid.uuid4()); m["new"]=[]'
cp "$p/identity.json" "$t/clone"
./agentctl status | grep -Fx Atlas
./agentctl remember 'from a clone'
cmp "$p/identity.json" "$t/clone"
# Damaged or newer manifests are refused and never replaced or rewritten.
for bad in 'm["schema_version"]=2' 'm["schema_version"]=True' 'm["schema_version"]="1"' 'm["id"]="x"' \
  'm["id"]="6ba7b810-9dad-11d1-80b4-00c04fd430c8"' 'm["id"]=m["id"].upper().replace("0","A")' 'del m["id"]' \
  'm["name"]="a\nb"' 'del m["lineage"]' 'm["lineage"]["parent"]="x"' 'del m["lineage"]["parent"]' 'm=[]' 'm=None'; do
  variant "$bad"; cp "$p/identity.json" "$t/damaged"
  reject status; reject init Other; reject remember x
  cmp "$p/identity.json" "$t/damaged"
done
for raw in '' '{' $'\xff'; do
  printf '%s' "$raw" > "$p/identity.json"; reject status; reject init Other
done

echo '-- other'
mkdir "$t/other"
AGENTOO_DEV_DIR=$t/other ./agentctl status | grep -Fx Uninitialized
AGENTOO_DEV_DIR=$t/other ./agentctl | grep -Fx Uninitialized
reject bogus
[[ -z $(find "$t" -name '.identity.*') ]]
unset AGENTOO_DEV_DIR
# Never access a real home during tests.
AGENTOO_DEV_DIR=$t/missing reject status
echo PASS
