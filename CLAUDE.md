# Working on Agentoo with Claude Code

Aaron Artea owns direction. Work directly in this tree. Read README.md, docs/ARCHITECTURE.md and docs/DECISIONS.md, and inspect the scripts, before changing anything. Keep the `agentctl` CLI stable. Never format a host device or replace existing state; tests create their own file-backed disks. Do not publish or push. Record user-visible changes in CHANGELOG.md.

Before committing, run as an ordinary user: `bash test.sh`, and after any change to the image, `./build.py`, `tests/image.py` and `tests/boot.py`. Keep model providers, GPU support, network services and autonomous execution out of 0.1.0.

## Principle

An agent's identity, persistent state, execution permissions and operating environment are independently managed. Never read permissions from the state disk or the identity. Keep the identity portable: read docs/IDENTITY.md before touching anything that reads or writes it. Document future capabilities in docs/ROADMAP.md rather than building them early. No networking before authenticated identity and duplicate detection. Never commit ISOs, disks or build artifacts.

## First milestone: met 2027-01-01

`tests/boot.py` automates steps 1 to 4 below. Keep it passing.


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
5. For each release, report changes, exact build inputs and digests, ISO checksum and size, VM settings, test transcript and remaining blockers. Distinguish tests executed from proposed checks. If blocked, deliver patches and a precise next command. Keep model providers, GPU support, network services and autonomous execution out of this milestone.
