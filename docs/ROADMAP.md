# Roadmap

See [Future projects & nice-to-haves](FUTURE.md) for experiments without a target release.

The foundation is in release-candidate testing. Later stages describe planned work.

## v0.1.0: foundation

Boot, persistence, identity, reliability. Leaves release candidate status after validation on
independent hardware.

## v0.2.0: agent lifecycle

| Operation | Identity | State | `lineage` |
| --- | --- | --- | --- |
| Snapshot | Recorded in the snapshot | Copied at one point in time | Unchanged |
| Restore | Same id | Replaced by the snapshot's | Unchanged |
| Migrate | Same id | Moved; the source is retired | Unchanged |
| Clone | New id | Copied | `origin: cloned`, `parent`: source id |

Requirements that follow from the architecture:

- **Work on a disk that is not in use**, from outside the agent's session. An agent must not be able
  to clone, restore or replace itself.
- **Version the state format first.** Snapshots outlive the release that made them. Today the
  absence of a version means format 1.
- **Make identity and state separately movable**, including state without identity.
- **Never overwrite.** Restore into a new disk, or require the old one to be set aside first.
- **Verify** every snapshot by checksum before use. A checksum detects damage, not tampering.
- **Leave out execution permissions.** A snapshot must not carry or request them. The operator
  chooses them at each boot.

To decide before starting:

1. Does a clone inherit all of its parent's notes, or start empty by default?
2. Is a snapshot a disk image, or an archive that does not depend on ext4?
3. Does migration disable the source, or only tell the operator to?

## Prerequisites for networked operation

No Agentoo release gets networking until both of these exist.

**Authenticated identity.** Today the `id` is a claim that anyone with the disk can edit. An agent
needs a key pair bound to its `id`, so that others can verify it. Open problems: where the private
key lives, given that the agent can read its own disk; rotation and revocation; and proving that a
parent approved a clone.

**Duplicate detection.** Copying a disk, or restoring a snapshot while the original still runs,
makes two agents with one `id`. Two offline copies cannot discover this by themselves, and **keys
alone do not solve it, because copying the disk copies the key**. It needs a shared point of
reference, such as a registry that grants one active lease per `id`, or keys held in hardware that
cannot be copied. The design must also say what happens when a duplicate is found.

v0.2.0 makes duplicates easier to create, so its tools must warn about them even though they cannot
yet detect them.

## Later

AI inference, agent daemons (and with them OpenRC), a developer execution profile, UEFI and physical
hardware. Each needs its own design. Inference waits until the foundation is validated.
