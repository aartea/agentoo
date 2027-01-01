# Agent identity

`identity.json` on the state disk says who an agent is. It is independent of the agent's state,
its permissions and the system it runs on; see [ARCHITECTURE.md](ARCHITECTURE.md). So the manifest
never names an OS version, host, disk, path or permission.

## Manifest, schema 1

    {
      "schema_version": 1,
      "id": "8e7730f4-ef71-41ca-a789-87892afb1f36",
      "name": "Atlas",
      "created_at": "2027-01-01T14:31:57Z",
      "lineage": {
        "origin": "created",
        "parent": null
      }
    }

| Field | Meaning |
| --- | --- |
| `id` | UUIDv4, lowercase. The identity. Never changes |
| `name` | A label for people. Not unique. A letter, then up to 31 letters, digits, `_` or `-` |
| `created_at` | UTC time the id was made |
| `lineage.origin` | How the id came to be: `created`, `legacy`, or a value added by a later tool |
| `lineage.parent` | `id` of the agent this one was cloned from, or `null` |

Rules for every reader and writer:

- Refuse a `schema_version` higher than you know. Never rewrite or replace that file.
- Ignore fields you do not know, and preserve them if you rewrite the file.
- Optional additions do not change `schema_version`. Anything an older reader would get wrong
  does.
- Create the file atomically, and never over an existing one.

`agentctl` only creates manifests. It never edits one. A damaged manifest is an error to repair
from a backup, never a reason to mint a new id.

## Existing disks

The first prototype stored only a name, in a file called `identity`. The first command that
needs the identity, which is the status shown at boot, gives it a manifest with a new id and
`"origin": "legacy"`. `created_at` is then the time of the upgrade, because the original time was
never recorded. Notes and projects are untouched, and the old file stays so that an older image
can still read the disk. `identity.json` is authoritative from then on.

## Limits

Schema 1 can already represent cloning, migration and restoration. The tools are planned for v0.2.0
in [ROADMAP.md](ROADMAP.md).

Copying a disk is not cloning: both copies claim to be the same agent, and nothing detects that.

The manifest is a claim, not proof. The agent can edit its own file, and so can anyone with the
disk. Authenticated identity and duplicate detection are prerequisites for networked operation.
