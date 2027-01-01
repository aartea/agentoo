#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Copyright 2027 Aaron Artea
# vm.sh create   make state.img once; refuses to replace an existing one
# vm.sh          boot in a window
# vm.sh serial   boot in this terminal (Ctrl-A X kills the VM)
set -euo pipefail
cd "$(dirname "$0")"
case ${1:-run} in
 create)
  work=$(mktemp -d ./.new.XXXXXX)
  trap 'rm -rf -- "$work"' EXIT
  truncate -s 2G "$work/disk"
  PATH=$PATH:/sbin:/usr/sbin mkfs.ext4 -q -L AGENTOO -E root_owner=0:0 "$work/disk"
  ln -T "$work/disk" state.img
  exit ;;
 run) display=() ;;
 serial) display=(-display none -serial mon:stdio) ;;
 *) echo 'Usage: bash vm.sh [create|serial]' >&2; exit 1 ;;
esac
[[ -f agentoo.iso ]] || { echo 'agentoo.iso not found; run build.sh' >&2; exit 1; }
[[ -f state.img && ! -L state.img ]] || { echo 'state.img not found; run: bash vm.sh create' >&2; exit 1; }
accel=(-accel tcg)
if [[ -r /dev/kvm && -w /dev/kvm ]]; then accel=(-accel kvm -cpu host); fi
exec qemu-system-x86_64 "${accel[@]}" -m 2048 -smp 2 -nic none -boot d -cdrom agentoo.iso \
  -drive file=state.img,format=raw,if=virtio "${display[@]}"
