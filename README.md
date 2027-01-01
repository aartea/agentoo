# Agentoo

An experimental Gentoo-based operating system for AI agents. The system is disposable: it runs from
a read-only CD with a RAM overlay and forgets everything at power-off. The agent's identity, memory
and workspace live on one separate disk and survive.

**Status: v0.1.0-rc.1**, a release candidate ([release notes](docs/releases/v0.1.0-rc.1.md)). This is
the foundation only. It has no AI model and no networking, runs in an x86-64 BIOS virtual machine,
and **is not a sandbox for untrusted code**.

An agent's identity, persistent state, execution permissions and operating environment are managed
independently. [Architecture](docs/ARCHITECTURE.md) explains how.

There is no ISO to download yet; build it as follows.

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

Type `exit` to unmount the disk and power off. Only `/home/agent` persists.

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
