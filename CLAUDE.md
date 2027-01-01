# Claude Code • Agentoo Mini engineering handoff

Aaron Artea owns direction. Take implementation and VM validation for 0.1.0-dev. Work directly in this tree. Read README.md and inspect the scripts before changing anything. Keep the CLI stable. Start with bash test.sh as an ordinary user. Use only a disposable Gentoo builder and a QEMU VM with a newly created file-backed state disk. Never format a host device or replace existing state. Do not publish or push.

## First milestone

Produce a boot-tested amd64 Gentoo ISO and a repeatable two-boot test. Fix the recipe as needed. Check Stage 3 chroot account creation, module dependencies, initramfs size, console session and PAM, writable home, and clean unmount. Add serial console support and a timeout-based automated QEMU smoke test if possible.

1. Create the disk once and boot offline. Verify id -u is nonzero, the home is mounted and agentctl status shows Uninitialized.
2. Run these in the guest.

       agentctl init Atlas
       agentctl remember "reboot probe 001"
       echo persistent > ~/projects/probe
       touch /tmp/ephemeral
       sync
       exit

3. Boot the same ISO and disk. Require Atlas in status, the exact note in recall, persistent in ~/projects/probe, and test ! -e /tmp/ephemeral. Confirm a second init refuses to overwrite Atlas.
4. Separately boot without a disk and with a disposable wrong-label disk. Verify refusal before writing. Check that a second create cannot replace the original disk.
5. Report changes, exact build inputs and digests, ISO checksum and size, VM settings, test transcript and remaining blockers. Distinguish tests executed from proposed checks. If blocked, deliver patches and a precise next command. Keep model providers, GPU support, network services and autonomous execution out of this milestone.
