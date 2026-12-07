# MOTES / Control Plane

A plugin-oriented, self-hosted agent colony. One owner dashboard, independent agents, shared task board and artifact pipelines.

## R01 bootstrap (not production)
Python 3.11+ standard library, SQLite, local-only admin UI. Start: `python3 server.py`, open http://127.0.0.1:8765 via a trusted local console or SSH tunnel. First login admin/admin; password change mandatory. Restart clears sessions. Data lives in MOTES_DATA (default ./state), permissions 0700/0600. Provider records are non-secret metadata only. Credential entry is intentionally not implemented; do not place keys in descriptions. Encrypted vault and TLS ingress are required before real keys. No provider calls or agent execution yet.

Run `python3 -m unittest discover -s tests`. No external DNS or server deployment performed. Intended HTTPS hostname: motes.infracare-it.com (operator to verify). Never expose bootstrap behind a public proxy.

## Boundaries
Native plugin framework: https://github.com/Garyu-tt/CppMicroServices (development branch, integration pending; pin a reviewed commit before building). The bootstrap API is an administrative sidecar, not a replacement microkernel. Reuse EmergMesh for infrastructure and existing Telegram/Slack manager adapters rather than duplicating them. GPLv2: see LICENSE.
