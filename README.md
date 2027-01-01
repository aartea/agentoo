# Agentoo Mini • 0.1.0-dev

An independent Gentoo experiment for a disposable, offline x86-64 VM. The prototype loads a full Stage 3 into RAM through a gzip initramfs. A small Bash PID 1 mounts one dedicated ext4 disk and opens an ordinary local account. Only the home directory is backed by that disk. Notes are plaintext. No AI inference, isolation for untrusted code, networking, or daemon is included. Use only trusted images in a throwaway VM. The volume label is a convenience check, not authentication.

## Try the CLI on Linux without building
Run as a normal user in the extracted directory. If ZIP permissions were lost, run chmod +x agentctl first.

    bash test.sh
    export AGENTOO_DEV_DIR="$(mktemp -d)"
    ./agentctl init Atlas
    ./agentctl remember "My first project is Agentoo"
    ./agentctl recall
    ./agentctl status

The override is for local testing. Unset it before using a mounted VM home. Use agentctl shell after init to work inside projects.

## Experimental ISO recipe • unverified

Use a disposable amd64 Gentoo builder with at least 15 GiB free. Supply a verified amd64 glibc OpenRC Stage 3 tarball from https://www.gentoo.org/downloads/ and a matching kernel and modules from the builder. Verify Gentoo signatures before running any chroot. Use a generic distribution kernel with gzip initramfs, devtmpfs, VGA console, virtio PCI/block, ext4 and Magic SysRq support. Install GNU tar, gzip, cpio, kmod, GRUB with i386-pc support and xorriso. Run from this directory as root on the builder, adjusting paths for the running kernel.

    bash build.sh /path/to/stage3.tar.xz "/boot/vmlinuz-$(uname -r)" "$(uname -r)"

Transfer agentoo.iso to the source directory on a graphical Linux host with QEMU x86, GNU coreutils and e2fsprogs. As a normal user run

    bash vm.sh create
    bash vm.sh

Create once. The helper formats a fresh sparse file inside a private temporary folder and refuses to replace state.img. No physical disk is needed. Type exit from the main guest shell for clean shutdown. Run bash vm.sh again with the same disk. See CLAUDE.md for the acceptance test.

## Evidence

Bash syntax checks and test.sh passed on Debian as an ordinary user. Directory tests only exercise independent CLI processes. ISO generation, kernel boot, guest login, actual persistence and shutdown remain unverified. The full Stage 3 and modules may require more RAM. This is a validation build before trimming the system or adopting Catalyst, OpenRC startup and SquashFS.
