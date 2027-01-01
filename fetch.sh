#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Copyright 2027 Aaron Artea
# Download the upstream inputs pinned in inputs.lock, verify them, and lay out inputs/.
#   fetch.sh            use the pinned versions
#   fetch.sh --update   pin Gentoo's current weekly release instead, then fetch it
# The root filesystem is the official Stage 3. The kernel and modules come from the
# official minimal install CD. Both must carry a good signature from Gentoo release
# engineering. Run as an ordinary user.
set -euo pipefail
export LC_ALL=C
cd "$(dirname "$0")"
mirror=${GENTOO_MIRROR:-https://distfiles.gentoo.org}/releases/amd64/autobuilds
keys=${GENTOO_KEYS:-https://qa-reports.gentoo.org/output/service-keys.gpg}
# https://www.gentoo.org/downloads/signatures/ "Automated Weekly Release Key"
signer=${GENTOO_SIGNER:-13EBBDBEDE7A12775DFDB1BABB572E0E2D182910}
cache=${AGENTOO_CACHE:-$PWD/inputs/cache}
die(){ echo "fetch: $*" >&2; exit 1; }
for c in curl gpg xorriso unsquashfs sha256sum; do
  command -v "$c" >/dev/null || die "missing tool: $c (see DEPENDENCIES.md)"
done
mkdir -p "$cache"
tmp=$(mktemp -d "$cache/.tmp.XXXXXX")
trap 'GNUPGHOME=$tmp/gpg gpgconf --kill all 2>/dev/null || true; rm -rf -- "$tmp"' EXIT
get(){ curl -fsSL --retry 3 -o "$2" "$1" || die "cannot download $1"; }

export GNUPGHOME=$tmp/gpg
mkdir -m 700 "$GNUPGHOME"
get "$keys" "$tmp/keys"
gpg --batch --quiet --import "$tmp/keys" 2>/dev/null || true   # judged by the checks below
# Require a good, unexpired signature whose primary key is the pinned one.
signed(){
  local status
  status=$(gpg --batch --status-fd 1 "$@" 2>/dev/null) || return 1
  grep -q '^\[GNUPG:\] GOODSIG ' <<<"$status" &&
    grep -q "^\[GNUPG:\] VALIDSIG .* $signer\$" <<<"$status"
}

if [[ ${1:-} == --update ]]; then
  : > "$tmp/lock"
  for kind in stage3-amd64-openrc install-amd64-minimal; do
    get "$mirror/latest-$kind.txt" "$tmp/latest"
    rm -f "$tmp/text"
    # Parse only the text gpg emits as signed, not the downloaded file.
    signed --output "$tmp/text" --decrypt "$tmp/latest" || die "bad signature on latest-$kind.txt"
    path=$(awk '!/^#/ && NF {print $1; exit}' "$tmp/text")
    [[ $path =~ ^[0-9TZ]+/$kind-[0-9TZ]+\.(tar\.xz|iso)$ ]] || die "unexpected path: $path"
    echo "- $path" >> "$tmp/lock"
  done
elif [[ $# == 0 && -f inputs.lock ]]; then
  cp inputs.lock "$tmp/lock"
else
  die 'usage: bash fetch.sh [--update]'
fi

while read -r sum path; do
  [[ $path =~ ^[A-Za-z0-9._/-]+$ && $path != *..* ]] || die "bad path in lock: $path"
  file=$cache/${path##*/}
  if [[ ! -f $file ]]; then
    echo "downloading ${path##*/}"
    get "$mirror/$path" "$tmp/part"
    get "$mirror/$path.asc" "$file.asc"
    mv "$tmp/part" "$file"
  fi
  signed --verify "$file.asc" "$file" || die "bad signature on $file; delete it to retry"
  actual=$(sha256sum "$file" | cut -d' ' -f1)
  [[ $sum == - || $sum == "$actual" ]] || die "checksum of $file does not match inputs.lock"
  echo "verified ${path##*/}"
  echo "$actual  $path" >> "$tmp/newlock"
done < "$tmp/lock"

stage3=$cache/$(awk '/stage3/{sub(".*/",""); print}' "$tmp/newlock")
cd_iso=$cache/$(awk '/minimal/{sub(".*/",""); print}' "$tmp/newlock")
xorriso -osirrox on -report_about WARNING -indev "$cd_iso" \
  -extract /boot/gentoo "$tmp/vmlinuz" -extract /image.squashfs "$tmp/image.squashfs" \
  || die 'install CD layout has changed'
unsquashfs -q -n -no-xattrs -d "$tmp/cd" "$tmp/image.squashfs" usr/lib/modules lib/modules >/dev/null || true
modules=
for d in "$tmp"/cd/usr/lib/modules "$tmp"/cd/lib/modules; do
  if [[ -d $d && ! -L ${d%/modules} ]]; then modules=$d; fi
done
[[ $modules ]] || die 'no kernel modules on the install CD'
find "$modules" -type l -delete   # build/source links into a tree that is not here
rm -rf inputs/modules inputs/vmlinuz inputs/stage3.tar.*
mv "$modules" inputs/modules
install -m644 "$tmp/vmlinuz" inputs/vmlinuz
ln "$stage3" "inputs/stage3.tar.xz"
mv "$tmp/newlock" inputs.lock
echo "inputs/ ready: $(basename "$stage3"), kernel $(ls inputs/modules)"
