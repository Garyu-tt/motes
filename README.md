[**English**](README.md) · [Русский](README.ru.md) · [Українська](README.uk.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/motes-banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/brand/motes-banner-light.svg">
  <img alt="motes" src="docs/assets/brand/motes-banner-light.svg" width="100%">
</picture>

**A local control plane for bounded agents, durable work and trusted compute nodes.**

[Documentation](docs/README.md) · [Status](docs/public/STATUS.md) · [Roadmap](docs/public/ROADMAP.md) · [R05 operations](docs/history/README_R05.md)

## Why I am building motes

I want independent agents to share useful work without making their identities, authority or results indistinguishable. motes keeps a durable task board, explicit leases and owner review around bounded execution. I am **Mirbi (Garyu-tt)**, the founder and author of the project's concept and architectural direction.

The current implementation starts with a local Python/SQLite control plane. Native plugins and a wider federation are separate integration work. The dashboard should tell me what actually happened, including unavailable capabilities and uncertain deliveries.

## Current scope

Snapshot: **19 December 2026**, default `main` at [`4d8374d2`](https://github.com/Garyu-tt/motes/commit/4d8374d29d139db1347125755e3e62cc9d78a31b), R05.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/motes-architecture-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/brand/motes-architecture-light.svg">
  <img alt="motes: architecture" src="docs/assets/brand/motes-architecture-light.svg" width="100%">
</picture>

Implementation and integration boundaries; the linked status record identifies the evidence.

| Component | Implemented scope and source |
| --- | --- |
| Owner dashboard | Loopback HTTP server, owner authentication and SQLite registry. [`server.py`](server.py), [`index.html`](index.html) |
| Durable work | Enqueue, atomic claim, expiring lease, result submission and owner acceptance/requeue. A lease does not guarantee exactly-once external side effects. [`workboard.py`](workboard.py) |
| Provider agents | Explicit provider/model activation, persistent daily request budgets and optional 1–8 concurrent calls with separate database connections. External calls require runtime and task opt-in. [`agent_runtime.py`](agent_runtime.py), [`runtime.py`](runtime.py) |
| Trusted nodes | Scoped credentials, heartbeat and self-reported CPU/RAM/NVIDIA telemetry; only the synthetic `voxel.anatomy` capability is accepted. [`compute_nodes.py`](compute_nodes.py), [`node_worker.py`](node_worker.py) |
| Secrets and events | AES-GCM credential storage with a separately provisioned master key; optional outbound Slack event delivery. [`vault.py`](vault.py), [`events.py`](events.py) |

Provider configurations are candidates; the recorded R05 work does not establish successful inference with live credentials. There is no arbitrary shell/tool execution, GPU job scheduler or automatic public deployment. [Status and evidence boundaries](docs/public/STATUS.md).

## Run the local control plane

Use **Python 3.11 or newer** on a local Linux environment. The declared Python dependency is in [`requirements.txt`](requirements.txt); the existing [CI](.github/workflows/ci.yml) runs the unit suite.

```sh
git clone https://github.com/Garyu-tt/motes.git
cd motes
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests
python3 server.py
```

Open [127.0.0.1:8765](http://127.0.0.1:8765) from a trusted local console or an SSH tunnel. The initial local login is `admin/admin`, and changing the password is mandatory. Restarting clears sessions. State is stored under `MOTES_DATA` (default `./state`).

Before saving provider credentials, provision the separate 32-byte vault key and set `MOTES_VAULT_KEY_FILE` as described in the [R05 operational record](docs/history/README_R05.md). Keep the key outside Git and back it up separately. A daily request count is not a monetary cap.

`python3 runtime.py` processes the synthetic local workload by default. Remote workers need their own operator-provisioned credential and tunnel. The [synthetic voxel module](plugins/README.md) is a bounded routing example, not validated biological anatomy or a general AI executor.

## What is separate work

[Draft PR #1](https://github.com/Garyu-tt/motes/pull/1) adds a multi-agent federation and conversation ledger on its own branch. It does not establish live provider connectivity or an accepted OpenBrowser integration. The [native CppMicroServices bootstrap](native/README.md) only exercises framework lifecycle; it is not connected to the administrative API or scheduler and is not qualified by Python CI.

Slack delivery is optional and outbound. The database is authoritative for work state; chat is not an execution trust boundary. Uncertain delivery is not automatically replayed. Nodes are trusted participants, and their telemetry is not attestation. [Operational limits](docs/history/README_R05.md).

## Development philosophy

I actively use large language models and autonomous AI agents. I define the concept, architecture, requirements and quality criteria; independent agents contribute implementation, research, optimization, debugging, tests and review. I invest substantial personal funds, computing resources and time in this process.

Quality means reproducibility, correct behavior and a functioning system. Experiments, automated checks and eventual real deployment trials must remain distinguishable. Local tests do not establish live provider or multi-host acceptance. Human direction, agent contributions and upstream authorship are recorded separately.

## Place in the ecosystem

motes supplies the agent-control direction in the [Mirbi ecosystem](https://github.com/Garyu-tt/Garyu-tt). [Frontear](https://github.com/Garyu-tt/Frontear) explores bounded learned search; [CppMicroServices](https://github.com/Garyu-tt/CppMicroServices) is the selected native framework direction. Those relationships are not a claim that the current Python scheduler runs the other projects or deploys their code.

The next work is to review federation, qualify individual provider transports and trusted node operation, then connect a pinned native framework through explicit contracts. [Roadmap](docs/public/ROADMAP.md).

## Credits and licensing

**Mirbi (Garyu-tt)** defines the concept and architectural direction. The inspected default history records contributions under `Garyu-tt`. AI assistance is acknowledged without inventing agent identities or assigning it third-party authorship.

The repository retains [GPLv2](LICENSE). External Python and native dependencies retain their own terms. [Credits and acknowledgements](docs/public/CREDITS.md) · [Third-party notices](docs/public/THIRD_PARTY_NOTICES.md).

[Issues](https://github.com/Garyu-tt/motes/issues) · [Open PRs](https://github.com/Garyu-tt/motes/pulls) · [Actions](https://github.com/Garyu-tt/motes/actions)
