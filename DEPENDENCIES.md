# Dependencies

## Upstream inputs

Pinned by path and SHA-256 in `inputs.lock`. Each must also carry a good signature from the
Gentoo Automated Weekly Release Key, `13EBBDBEDE7A12775DFDB1BABB572E0E2D182910`
([published here](https://www.gentoo.org/downloads/signatures/)).

| Input | Used for |
| --- | --- |
| `stage3-amd64-openrc` | The whole root filesystem, and every program in the initramfs |
| `install-amd64-minimal` ISO | Only `/boot/gentoo` (kernel) and its modules |

Hosts contacted, by `fetch.sh` only: `distfiles.gentoo.org`, `qa-reports.gentoo.org`.

## Build host tools

The tested versions are Ubuntu 24.04's. The Gentoo atoms are untested as a build host.

| Tool | Tested | Ubuntu package | Gentoo atom |
| --- | --- | --- | --- |
| Python 3.11+ (standard library only) | 3.12 | python3 | dev-lang/python |
| squashfs-tools 4.5+ with zstd | 4.6.1 | squashfs-tools | sys-fs/squashfs-tools[zstd] |
| GRUB, i386-pc modules | 2.12 | grub-common, grub-pc-bin | sys-boot/grub, GRUB_PLATFORMS=pc |
| xorriso | 1.5.6 | xorriso | dev-libs/libisoburn |
| kmod | 31 | kmod | sys-apps/kmod |
| readelf | 2.42 | binutils | sys-devel/binutils |
| gzip, xz, zstd | | gzip, xz-utils, zstd | app-arch/* |
| curl, GnuPG (fetch) | | curl, gnupg | net-misc/curl, app-crypt/gnupg |
| QEMU x86, e2fsprogs (run, test) | 8.2.2, 1.47.0 | qemu-system-x86, e2fsprogs | app-emulation/qemu, sys-fs/e2fsprogs |

    sudo apt-get install python3 squashfs-tools grub-common grub-pc-bin xorriso kmod \
      binutils gzip xz-utils zstd curl gnupg qemu-system-x86 e2fsprogs

Different tool versions may produce a different, equally valid ISO checksum.

On Windows, running a finished ISO needs only QEMU and the PowerShell that comes with Windows.
