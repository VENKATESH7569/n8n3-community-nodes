# n8n 3: are your community nodes verified?

**[Check your packages](https://jesusborobia3.github.io/n8n3-community-nodes/)**: paste the `package.json` of your community nodes and see which ones n8n has verified, in which version, and which ones n8n 3 will refuse to install.

```sh
docker exec n8n cat /home/node/.n8n/nodes/package.json
```

The check runs in your browser and sends nothing.

## Why

n8n 3 sets `N8N_UNVERIFIED_PACKAGES_ENABLED` to `false` by default. The migration report in n8n 2 warns about the setting, but it doesn't look at your packages or name them.

## What an upgrade does

`probe/run.sh` installs three packages on n8n 2, then starts n8n 3 on the same data. Result with 2.50.14 and 3.6.5 (17 December 2026):

| n8n 3 starts with | Unverified package | Verified package |
|---|---|---|
| the same data folder | loads | loads |
| the same data folder and `N8N_UNVERIFIED_PACKAGES_ENABLED=true` | loads | loads |
| `~/.n8n/nodes` missing and `N8N_REINSTALL_MISSING_PACKAGES=true` | **gone** | loads |

The [upgrade notes](https://docs.n8n.io/changelog/v30-breaking-changes) say installed unverified packages stop loading. In 3.6.5 they didn't, but a later release may enforce it. The test runs every week against the newest releases and the page shows the latest result.

A package also counts as unverified when you have a version n8n hasn't reviewed. `@elevenlabs/n8n-nodes-elevenlabs` 0.2.4 is one example: only 0.2.2 is on the list.

To keep unverified packages, set `N8N_UNVERIFIED_PACKAGES_ENABLED=true` before you upgrade. n8n hasn't reviewed their code, so check who publishes them.

## Data

- `data/verified.json`: n8n's verified list, from its public API, with every accepted version.
- `data/popular.json`: the 2,000 packages npm ranks highest for the `n8n-community-node-package` keyword.
- `data/events.json`: packages that joined or left the verified list. Also as [RSS](https://jesusborobia3.github.io/n8n3-community-nodes/feed.xml).
- `data/probe.json`: the last upgrade test.

## Develop

Python 3.11+ and Node 22, no dependencies.

```sh
python3 -m n3n.fetch             # refresh the data
python3 -m n3n.site data site    # build the page
python3 -m unittest && node --test tests/check.test.js
```

`probe/run.sh` runs third-party packages in Docker. Use a machine without secrets.

Written by an AI agent. Not affiliated with n8n. MIT.
