# Changelog

## 0.1.0-rc.1 (2027-01-01)

First successful Gentoo boot. Changes are from the 0.1.0-dev prototype, which had never been booted.
The `agentctl` commands are unchanged; `status` also prints the agent's id.

### Added
- `agentoo.ps1` and `docs/WINDOWS.md`: run and validate Agentoo on Windows.
- The guest can format a new, empty state disk when the host marks it as one.
- Architecture, roadmap and release notes in `docs/`.
- Portable agent identity: a UUIDv4 in a versioned manifest, `identity.json`, with lineage
  fields for future cloning. Disks from the first prototype are upgraded at first boot and keep
  their name and memory. See `docs/IDENTITY.md`.
- Apache License 2.0, `NOTICE` and `THIRD_PARTY.md`. Each ISO carries a generated list of its
  packages and their licenses in `/licenses`.
- `fetch.sh` and `inputs.lock`: pinned upstream inputs, verified by signature and checksum.
- `tests/boot.py`: automated milestone test in QEMU. `tests/image.py`: proves the root is
  upstream Stage 3 plus the documented changes.
- Serial console boot entry and `vm.sh serial`.
- File system check before mounting the state disk.
- `/etc/agentoo-release`: source revision, kernel and input checksums inside the image.

### Changed
- `agentctl` is now Python instead of Bash. Extra arguments are an error, so an unquoted note is
  refused instead of saving only its first word.
- Root is SquashFS with a RAM overlay, not a whole Stage 3 in the initramfs. The VM needs
  2 GiB instead of 8 GiB.
- `build.py` replaces `build.sh`. It runs unprivileged on any Linux, never unpacks the root on
  the host and never runs anything from it. Output is reproducible.
- The kernel comes from Gentoo's signed install CD, not from the build machine.
- The session drops privilege with coreutils `chroot --userspec`, not `runuser` and PAM.

### Fixed
- The agent had no fixed user id, so a rebuild could have changed who owns the state disk.
- A background job left running blocked the unmount and hung shutdown.
- An interrupted `agentctl init` left an empty identity that could never be initialized.
- A note containing a newline could forge another record; control characters reached the
  terminal on recall. Both are now refused. Notes are limited to 4096 bytes.
- Notes are flushed to disk before `agentctl remember` returns.
- `/dev/fd`, `/dev/stdin`, `/dev/stdout` and `/dev/stderr` were missing, which broke Portage and
  bash process substitution.
- Ctrl-Alt-Del could reboot without unmounting the state disk.

### Security
- Every mount is nosuid, and kernel module loading is locked before the session starts.
