# Status and evidence

Snapshot: **19 December 2026**. Default `main`: [`4d8374d29d139db1347125755e3e62cc9d78a31b`](https://github.com/Garyu-tt/motes/commit/4d8374d29d139db1347125755e3e62cc9d78a31b), R05.

| Scope | Source and actual boundary |
| --- | --- |
| Local control plane | [`server.py`](../../server.py) binds `127.0.0.1:8765`; owner sessions, SQLite state and mandatory bootstrap password change. It is not a public production service. |
| Work state | [`workboard.py`](../../workboard.py): durable atomic leases and review. Lease expiry can still allow duplicate external effects; accepted results require owner review. |
| Provider runtime | [`runtime.py`](../../runtime.py), [`agent_runtime.py`](../../agent_runtime.py): default sequential calls, optional 1–8 parallel calls, independent SQLite connections and persistent daily request budgets. No automatic arbitrary tools or shell. |
| Compute nodes | [`compute_nodes.py`](../../compute_nodes.py), [`node_worker.py`](../../node_worker.py): scoped credentials and synthetic `voxel.anatomy` jobs. CPU/RAM/NVIDIA telemetry is self-reported; no GPU scheduling, remote shell or attestation. |
| Tests | [`tests/`](../../tests/) includes loopback HTTP authorization and simultaneous agent lease cases; [CI](../../.github/workflows/ci.yml) uses Python 3.11. Local/mock evidence is not live-provider or deployed multi-host acceptance. |
| Native framework | [`native/`](../../native/) pins CppMicroServices `5131b48c034eb7d5340d5ca9c577c634633aa14b` and exercises lifecycle only. No administrative API bridge or scheduler integration; Python CI does not build it. |

## Open integration

[Draft #1](https://github.com/Garyu-tt/motes/pull/1), R06 federation, remains separate at `392b007fa9a0abccaf4e209e260eca6ca6749366`. It describes independent agent/provider/account identities, bounded ordered rounds, a persistent conversation ledger and idempotent reply replay. Its description explicitly leaves live provider connectivity and authorized OpenBrowser transport unverified.

The [R05 operational record](../history/README_R05.md) preserves further boundaries, including uncertain Slack delivery, node revocation limits and explicit external-call opt-in. This documentation change performs no inference calls, messages, node deployment or native-runtime qualification. [Index](../README.md).
