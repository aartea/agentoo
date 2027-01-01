# Design decisions

**Two stages, no OpenRC yet.** PID 1 is a short script because 0.1.0 has one session and no
services. OpenRC is present and untouched in the image. Move to it with the first real service
(networking or an agent daemon), not before; do not grow `init` into a service manager.

**SquashFS and overlay.** Unpacking about 1.5 GB of Stage 3 into RAM forced an 8 GiB VM. Now
only changed files use RAM, capped at half of memory.

**Kernel from the install CD.** It shares one signing key and release directory with Stage 3, so
there is one trust path and no Gentoo builder to maintain. The cost is a 1 GB download. The
alternative is `gentoo-kernel-bin` from Gentoo's binary host; revisit when the kernel needs
custom configuration.

**Upstream stays upstream.** The build adds `agent` (id 1000) to the four account files and adds
`/etc/agentoo-release`, `/home/agent`, `/usr/lib/agentoo/init` and `/usr/local/bin/agentctl`.
Nothing else differs, and `tests/image.py` enforces it. `/etc/os-release` still says Gentoo.

**Fixed id 1000.** The state disk stores numeric ownership. Changing it breaks existing disks.

**`chroot --userspec` to drop privilege.** In Gentoo `setpriv` needs `USE=caps` and `runuser`
needs `USE=pam`. coreutils is always there.

**The label is not authentication.** Anyone who can write the disk file can change the agent's
identity and memory. There is no encryption or integrity protection.

## Open questions

- **noexec on the workspace.** Kept from the handoff. An agent cannot run `./script` or a
  compiled binary from `~/projects`, yet `bash script` still works, so it costs more than it
  protects. Recommendation: drop it when agents start building software.
- **Identity is only a name.** Two agents called Atlas cannot be told apart. Consider adding a
  generated id before disks are shared, backed up or networked.
- **State format version.** There is none. Add one before the first incompatible change.
- **License.** The repository has none.

## Known limits

- BIOS boot from a CD only. No UEFI, Secure Boot, USB stick or physical hardware.
- The VM's power button is ignored; use `exit`.
- The agent shares the kernel with PID 1. A kernel exploit gets root in the guest and can then
  write the state disk. The VM is the security boundary.
