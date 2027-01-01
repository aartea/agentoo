#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ${1:-} == create ]]; then
  work=$(mktemp -d ./.new.XXXXXX)
  trap 'rm -rf -- "$work"' EXIT
  mkdir -p "$work/tree/home"
  truncate -s 2G "$work/disk"
  mkfs.ext4 -q -L AGENTOO -d "$work/tree" "$work/disk"
  ln -T "$work/disk" state.img
  exit
fi
[[ -f state.img && ! -L state.img && -f agentoo.iso ]]
exec qemu-system-x86_64 -m 8192 -smp 4 -nic none -boot d -cdrom agentoo.iso -drive file=state.img,format=raw,if=virtio
