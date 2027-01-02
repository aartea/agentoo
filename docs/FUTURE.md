# Future projects & nice-to-haves

These are experiments and open questions. None has a target release. See the [roadmap](ROADMAP.md) for planned work and the [README](../README.md) for what runs today.

## First experiment — compare two offline analyses

Can two researchers start from the same observations, try different methods and explain why their results differ?

1. Give an offline agent named Gauss a fixed, read-only dataset and a baseline analysis. Record the dataset digest, code revision, dependencies and random seed.
2. Shut down Gauss and snapshot its state. Create two clones with distinct IDs. Record their parent and source snapshot.
3. Give each clone the same input and a different statistical method. Keep their workspaces separate. Neither clone needs network access, trading credentials or live execution rights.
4. Compare the results, restore one clone to its own baseline and rerun it. Check that the other clone and the original are unchanged.

**Success means** an operator can trace both results to their inputs, reproduce the rerun within a declared tolerance and inspect the history after a restore. Compare the effort with a container and a mounted directory before adding more infrastructure.

## Future projects

| Project | What to try |
| --- | --- |
| Agent genealogy and comparison | Draw the tree of parents and snapshots. Compare notes, files, model revisions, policies, results and resource use across branches. |
| Selective inheritance | Preview which notes, files and preferences a clone would inherit. Keep credentials and execution grants outside the copy. Explore searchable notes, corrections, expiry and operator-approved shared collections. |
| Portable state and retirement | Publish a versioned archive specification and test import on a second runtime. Support state-only transfer. Distinguish moving an identity from creating a new one. On retirement, revoke access and retain an operator record. |
| Independent recovery | Version the OS, agent state, models, extensions and datasets separately. Check compatibility before switching versions. Test signed images, atomic upgrades and rollback while preserving newer work. |
| Operator audit log | Record approvals, lifecycle events and outcomes outside the guest. Restoring a disk must leave that history intact. Flag external effects that a restore cannot undo. |
| Runtime profiles and SDK | Describe packages, extensions, CPU, RAM and optional GPU access in a manifest. Benchmark minimal, developer and scientific profiles. Keep workload-specific adapters separate from the core. |
| Alternative runtimes | Retain QEMU as a baseline. Compare Firecracker microVMs on Linux and containers for startup time, memory, isolation and recovery. Test whether a FreeBSD reader can interpret exported state. |

## Networked experiments

The [networking prerequisites](ROADMAP.md#prerequisites-for-networked-operation) apply to every networked idea here. Authenticated identity and duplicate detection come first.

- **Controlled access.** Deny outbound connections by default. Let the operator authorize specific services and keep secrets outside agent disks.
- **Inference gateway.** Route requests to a local GPU server or approved providers. Enforce budgets and model access per agent. Record which model produced each result.
- **Fleet console.** Monitor agent health, resource use and lineage. Require operator approval for changes to authority.

## Nice-to-haves

- **First-run wizard** for role, storage, resource limits, permissions and backups. Show the equivalent CLI commands.
- **Optional natural-language controls** that preview the exact operation, risks and limits of undo. Allow edits or cancellation before approval. Keep the CLI usable on its own.
- **Deployment options** such as QCOW2, OVA, VHDX, OCI and raw images. Test recovery and review redistribution requirements before publishing binaries.

## Projects to study

| Reference | Design question for Agentoo |
| --- | --- |
| [OSAIMA / Interstellar OS](https://github.com/Blehh13/osaima) | What should an operator see before approving a command? |
| [NullBox](https://github.com/rohansx/nullbox) | How small can a runtime be while supporting a useful workload? |
| [ClawOS](https://github.com/mholovetskyi/clawos) | Where should microVM isolation end and inference routing begin? |
| [AgentOS](https://github.com/SecureAgentOS/agentos) | How quickly can a new operator complete a first boot and restore? |
| [Awnix](https://github.com/Aitherium/awnix) | How can an OS rollback preserve today's agent state? |
| [AgenticBSD](https://github.com/mp1987d-pixel/agenticbsd) | Which parts of the state format depend on Linux? |
