# Architecture

## Principle

An agent is not the machine it runs on. Agentoo manages four things independently, so that any
one can be replaced, moved or changed without altering the others:

| Component | What it is | Where it lives | Controlled by | Lifetime |
| --- | --- | --- | --- | --- |
| Identity | Who the agent is | `identity.json` on the state disk | Fixed when created | The life of the agent |
| Persistent state | What it remembers and works on | `notes`, `projects/` on the state disk | The agent | Kept, backed up or reset |
| Execution permissions | What it may do | Mount options and privileges set by PID 1 | The operator, at boot | One boot |
| Operating environment | What it runs on | The ISO | The operator | Disposable |

What that means in practice:

- The identity never names an OS version, host, disk, path or permission.
- Permissions are never read from the state disk or the identity. The agent can write both, so
  either would let it grant itself more.
- The OS image contains no identity and no state. Replacing it changes neither.
- State may be reset without changing who the agent is.

0.1.0 stores identity and state on one disk. They are separate files with separate formats, not
yet separately movable; that is v0.2.0 work.

## Boot

    BIOS → GRUB → Linux → initramfs-init → init (PID 1) → the agent's shell

1. **`initramfs-init`** loads every kernel module the system will use, finds the CD by label,
   mounts its SquashFS root read-only, puts a RAM overlay on top, and switches to it.
2. **`init`** locks module loading, finds the one virtio disk labelled `AGENTOO`, checks and
   mounts it, and starts one unprivileged session with no capabilities. Every mount is `nosuid`.
3. **On `exit`** it stops remaining processes, unmounts the disk and powers off.

Anything unexpected stops the boot with a message, before the disk is written.

### Creating a state disk

`vm.sh create` formats a file on the Linux host. Windows has no ext4 tools, so `agentoo.ps1`
attaches an empty file with the virtio serial number `AGENTOO-NEW`, and `init` formats it. Only the
host can set that serial. `init` also requires that it is the only virtio disk and that every byte
is zero.

## Build

    Gentoo mirrors → fetch.sh (signature, checksum) → inputs/ → build.py → agentoo.iso

`fetch.sh` accepts only files signed by Gentoo release engineering. `build.py` streams Stage 3 into
SquashFS without unpacking it on the host or running anything from it, and needs no root. The same
Git commit, inputs and tool versions give an identical ISO.

Agentoo changes nothing in Stage 3 except adding one account and the files it needs;
`tests/image.py` proves it on every build. Portage and OpenRC are there, unmodified.

## Security model

The VM is the boundary. Inside it, the unprivileged session and mount options limit accidents and
simple mistakes. They are not a sandbox for hostile code: the agent shares a kernel with PID 1.

The state disk is trusted input. There is no encryption, and nothing proves who wrote it.

See [IDENTITY.md](IDENTITY.md) for the manifest, [DECISIONS.md](DECISIONS.md) for the reasoning
behind these choices, and [ROADMAP.md](ROADMAP.md) for what comes next.
