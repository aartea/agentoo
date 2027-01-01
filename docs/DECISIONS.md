# Design decisions

Why things are as they are. [ARCHITECTURE.md](ARCHITECTURE.md) describes what they are.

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

**Guest-made state disks.** Windows cannot make ext4. Shipping a ready-made disk image would put a
binary in every release and give every agent's disk the same filesystem UUID. Formatting whichever
blank disk appears would be dangerous. So the host must mark the disk by serial number, and the
guest still checks that it is empty.

**Execution profiles.** 0.1.0 has one profile, *standard*: the workspace is mounted
`nodev,nosuid,noexec`. Programs there do not run directly, though `bash script` still does, so
this is a guard against accidents rather than a barrier. A future *developer* profile would drop
only `noexec`; `nodev` and `nosuid` stay in every profile. When it is built:

- The profile belongs to the operating environment: a boot menu entry passing
  `agentoo.profile=developer`. It must never be read from the state disk, which the agent can
  write, or from the identity, which must not depend on how it is run.
- An unknown profile stops the boot. No profile means standard.
- `init` applies it in one place, `home_opts`.

**agentctl is Python.** The manifest needs a real JSON parser. Stage 3 always includes Python,
because Portage needs it. It runs isolated (`-I`), so files in the workspace cannot be imported.

**State has no version number yet.** Its absence means format 1. Add one with the first
incompatible change, separate from the identity's `schema_version`.

**Apache License 2.0** for original code. See [THIRD_PARTY.md](../THIRD_PARTY.md) for the ISO.

## Known limits

- BIOS boot from a CD only. No UEFI, Secure Boot, USB stick or physical hardware.
- The VM's power button is ignored; use `exit`.
- The agent shares the kernel with PID 1. A kernel exploit gets root in the guest and can then
  write the state disk. The VM is the security boundary.
