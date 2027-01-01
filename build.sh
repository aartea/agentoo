#!/bin/bash
# Dedicated disposable amd64 Gentoo builder only.
set -euo pipefail
[[ $EUID == 0 && -e /etc/gentoo-release && $# == 3 ]] || { echo 'Usage on Gentoo as root: bash build.sh STAGE3 KERNEL KERNEL_RELEASE'; exit 1; }
stage=$(realpath "$1")
kernel=$(realpath "$2")
release=$3
[[ $release =~ ^[a-zA-Z0-9._+-]+$ && -d /lib/modules/$release ]]
out=$PWD/agentoo.iso
[[ ! -e $out ]]
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
r=$tmp/root
mkdir -p "$r" "$tmp/iso/boot/grub"
tar --numeric-owner -xpf "$stage" -C "$r"
mkdir -p "$r"/{proc,sys,dev,home/agent,usr/local/bin,lib/modules}
cp -a "/lib/modules/$release" "$r/lib/modules/"
depmod -b "$r" "$release"
if [[ ! -e "$r/dev/null" ]]; then mknod -m 666 "$r/dev/null" c 1 3; fi
chroot "$r" groupadd agent
chroot "$r" useradd -M -g agent -s /bin/bash -d /home/agent agent
chroot "$r" /bin/bash -ec 'for c in runuser setsid modprobe blkid mountpoint mount umount; do command -v "$c"; done'
install -m755 init "$r/init"
install -m755 agentctl "$r/usr/local/bin/agentctl"
cp "$kernel" "$tmp/iso/boot/kernel"
(cd "$r"; find . -print0 | cpio --null -o -H newc | gzip -1 > "$tmp/iso/boot/root.gz")
cat > "$tmp/iso/boot/grub/grub.cfg" <<'GRUB'
set timeout=1
menuentry "Agentoo Mini" {
 linux /boot/kernel console=tty0 rdinit=/init
 initrd /boot/root.gz
}
GRUB
grub-mkrescue -o "$tmp/image.iso" "$tmp/iso"
mv "$tmp/image.iso" "$out"
sha256sum "$out"
