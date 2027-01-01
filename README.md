# Agentoo Mini 0.1.0-dev

An experimental Gentoo-based operating system for AI agents. The system is disposable: it
runs from a read-only CD with a RAM overlay and forgets everything at power-off. The agent's
identity, memory and workspace live on one separate disk and survive.

The root filesystem is the official Gentoo Stage 3 with one account and three files added.
The kernel and modules come from the official Gentoo install CD.

It runs offline in an x86-64 BIOS virtual machine. It includes no AI model, network or
daemons, and **is not a sandbox for untrusted code**. Notes are plaintext.

## Build

On Linux as an ordinary user, with the tools in [DEPENDENCIES.md](DEPENDENCIES.md), about
5 GB free and network access for the first step:

    bash fetch.sh      # download and verify the Gentoo inputs pinned in inputs.lock
    ./build.py         # write agentoo.iso

The same commit, inputs and tool versions give an identical ISO. Gentoo removes old weekly
releases from its mirrors, so **keep `inputs/cache/`** if you need to rebuild later, or move to
the current release with `bash fetch.sh --update` and commit the new `inputs.lock`.

## Run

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
    tests/boot.py      # the v0.1.0 milestone in QEMU, about 3 minutes without KVM

To try `agentctl` without a VM, point `AGENTOO_DEV_DIR` at an empty directory.

## Layout

| File | Role |
| --- | --- |
| `fetch.sh`, `inputs.lock` | Download and verify pinned upstream inputs |
| `build.py` | Assemble the ISO |
| `initramfs-init` | Stage 1: load modules, mount CD root and RAM overlay |
| `init` | Stage 2, PID 1: attach state disk, run the session, power off |
| `agentctl` | The agent's identity and memory ([format](docs/IDENTITY.md)) |
| `vm.sh` | Create the state disk and run QEMU |

[docs/DECISIONS.md](docs/DECISIONS.md) explains the design and its limits.

## License

Copyright 2027 Aaron Artea. Agentoo's original source code is under the
[Apache License 2.0](LICENSE). The ISO also contains third-party software under other licenses;
read [THIRD_PARTY.md](THIRD_PARTY.md) before distributing one.
