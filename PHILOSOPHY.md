# Why Agentoo exists

An agent should outlive the machine it runs on.

Imagine a build assistant that spends a week investigating a failing test. You want to replace its operating system today. Which observations should it remember tomorrow? Which tools should it still be allowed to use? If you restore Monday’s work, what record remains of Tuesday’s mistakes?

Agentoo starts by separating those decisions.

## What travels with the agent

The current state disk carries an identifier, notes and a workspace. The boot image supplies the operating system. You can discard the session without discarding the work.

A UUID lets us refer to an agent across boots. Anyone who copies the disk can claim that UUID. Until we can authenticate identity and detect duplicate instances, networking stays out of scope.

## What belongs to the operator

The operator should decide where an agent runs, which capabilities it receives and when its state can be restored. A note saying “I had access yesterday” must never grant access today.

Take the build assistant. Moving it to a new machine should preserve its identity and retire the old instance. Creating a second assistant from its work should assign a fresh identity and record the parent. Restoring Monday’s snapshot should leave Tuesday’s operator log intact. These are design goals. The current release implements persistence only.

## How we will judge the next release

A container with a mounted directory can already preserve files. Agentoo has to earn the extra machinery. Start with one offline job, such as comparing two build logs and remembering which failures recur. Then test whether an operator can undo a bad change, explain what happened and move the work without accidentally copying permissions.

The [state format](docs/IDENTITY.md) should be understandable outside this OS. Gentoo gives us a starting point for tailoring images to a job. If a smaller runtime can carry the same state and enforce the same rules, it should be able to participate too.
