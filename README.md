# Agentoo

**An agent should outlive the machine it runs on.**

Agentoo is an experimental Gentoo-based OS for studying what an agent needs to carry from one session to the next. Boot a fresh VM, give the agent a name, save a note and shut down. Boot again with the same state disk. The agent keeps its ID, notes and project files. The operating system starts clean.

[Philosophy](PHILOSOPHY.md) · [Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md) · [Future projects & nice-to-haves](docs/FUTURE.md) · [Release notes](docs/releases/v0.1.0-rc.1.md)

## What you can test today

**v0.1.0-rc.1** is a source-only prerelease for x86-64 BIOS VMs. The release candidate passed 43 VM checks in QEMU. Native Windows validation is still pending. The PowerShell launcher was tested on Linux.

The guest runs from a read-only ISO with temporary changes in RAM. A separate disk stores `/home/agent`. There is no bundled AI model or guest networking. Use trusted workloads only. Notes are unencrypted, and copying a disk duplicates its identity.

For the fastest local check, run `bash test.sh` as an ordinary Linux user. To reproduce the candidate build, check out `v0.1.0-rc.1` in a Git clone before following the steps below.

## Build

On Linux, from a Git clone, as an ordinary user, with the tools in [DEPENDENCIES.md](DEPENDENCIES.md), about
5 GB free and network access for the first step:

    bash fetch.sh      # download and verify the Gentoo inputs pinned in inputs.lock
    ./build.py         # write agentoo.iso

The same commit, inputs and tool versions give an identical ISO. Gentoo removes old weekly
releases from its mirrors, so **keep `inputs/cache/`** if you need to rebuild later, or move to
the current release with `bash fetch.sh --update` and commit the new `inputs.lock`.

## Run

On Windows, copy `agentoo.iso` and `agentoo.ps1` to a folder and follow
[docs/WINDOWS.md](docs/WINDOWS.md). On Linux:

    bash vm.sh create  # once; refuses to replace an existing state.img
    bash vm.sh         # in a window, or "bash vm.sh serial" in this terminal (then press s)

In the guest:

    agentctl init Atlas
    agentctl remember "My first project is Agentoo"
    agentctl recall
    agentctl status
    agentctl shell     # a shell in ~/projects

Type `exit` to unmount the disk and power off. Boot again with the same disk and run `agentctl status` and `agentctl recall` to verify that Atlas and the note survived. Only `/home/agent` persists.

## Test

    bash test.sh       # agentctl alone, no VM; run as an ordinary user
    tests/image.py     # the ISO's root is upstream Stage 3 plus only the documented changes
    tests/boot.py      # the v0.1.0 milestone in QEMU, about 5 minutes without KVM

To try `agentctl` without a VM, point `AGENTOO_DEV_DIR` at an empty directory.

## Layout

| File | Role |
| --- | --- |
| `fetch.sh`, `inputs.lock` | Download and verify pinned upstream inputs |
| `build.py` | Assemble the ISO |
| `initramfs-init` | Stage 1: load modules, mount CD root and RAM overlay |
| `init` | Stage 2, PID 1: attach state disk, run the session, power off |
| `agentctl` | The agent's identity and memory ([format](docs/IDENTITY.md)) |
| `vm.sh`, `agentoo.ps1` | Create the state disk and run QEMU, on Linux and Windows |

Read more: [architecture](docs/ARCHITECTURE.md), [identity format](docs/IDENTITY.md),
[design decisions](docs/DECISIONS.md), [roadmap](docs/ROADMAP.md), [changelog](CHANGELOG.md).

## License

Copyright 2027 Aaron Artea. Agentoo's original source code is under the
[Apache License 2.0](LICENSE). The ISO also contains third-party software under other licenses;
read [THIRD_PARTY.md](THIRD_PARTY.md) before distributing one.

"Agentoo" is a working name pending trademark review. Agentoo is independent, and is not affiliated
with or endorsed by the Gentoo Foundation or the Gentoo project.
