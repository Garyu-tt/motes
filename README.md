# MOTES / Control Plane

A plugin-oriented, self-hosted agent colony. One owner dashboard, independent agents, shared task board and artifact pipelines.

## R02 local control plane (not production)
Python 3.11+, SQLite. Install `python3 -m pip install -r requirements.txt`; run `python3 server.py` and open http://127.0.0.1:8765 from a trusted local console or SSH tunnel. First login admin/admin; password change mandatory. Restart clears sessions. Data lives in MOTES_DATA (default ./state), permissions 0700/0600.

Provision a separate master key before entering credentials: `umask 077; mkdir -p "$HOME/.config/motes"; test ! -e "$HOME/.config/motes/vault.key" && head -c 32 /dev/urandom > "$HOME/.config/motes/vault.key"`. Set `MOTES_VAULT_KEY_FILE` to that absolute path when starting the server. Back up the key separately, never overwrite it, and never commit it. API credentials are encrypted with AES-GCM; UI returns only presence, not plaintext. Use a trusted local console or encrypted tunnel. Do not expose the local bootstrap through a public proxy.

Task board: enqueue by capability, claim with an expiring lease, submit result, accept or requeue. API `/api/work/{enqueue,claim,submit,review}` requires the owner session; independent worker credentials and automated adapters are not implemented. Task payloads and results must not contain secrets. A lease prevents simultaneous valid claims, not exactly-once side effects; workers must be idempotent. Trusted local synthetic worker: enqueue capability `voxel.anatomy` with `{}` or `{"preset":"synthetic-demo"}`, then run `python3 voxel_worker.py` as the same service user and with the same MOTES_DATA. Review the returned cell map in the Tasks page. This is a two-organ routing demo, not fly anatomy, a GPU model or a general-purpose AI executor. No native core deployment, external DNS or HTTPS yet. Intended hostname: motes.infracare-it.com (operator to verify).

Run `python3 -m unittest discover -s tests`. 

## Boundaries
Native plugin framework: https://github.com/Garyu-tt/CppMicroServices (development branch, integration pending; pin a reviewed commit before building). The bootstrap API is an administrative sidecar, not a replacement microkernel. Reuse EmergMesh for infrastructure and existing Telegram/Slack manager adapters rather than duplicating them. GPLv2: see LICENSE.

## R03 provider catalog and Slack

Startup seeds 17 provider slots and 17 draft agent passports without storing keys or enabling inference. A fixed-host text client supports 15 documented provider endpoints plus Cloudflare with an explicit account ID and Kiwi with an explicit LLM.kiwi confirmation and matching key prefix. All 17 slots are covered by candidate transport configurations; none have been tested with real credentials. Verify that each account matches its endpoint before entering keys. Enter keys in the local Providers page. Test a chosen provider explicitly using `printf 'Reply OK' | python3 provider_client.py openrouter MODEL_ID --allow-external-call`. This sends the prompt to the selected provider and may consume quota or incur charges. No automatic model choice, fallback, or billing assumptions.

Slack is the primary communication integration; Telegram is optional. `slack_bridge.py --send` publishes stdin using host-local MOTES_SLACK_BOT_TOKEN and MOTES_SLACK_CHANNEL (bot membership and chat:write scope required). No credentials, workspace IDs or channel IDs are committed. No inbound listener or automated task-event delivery yet. The database is authoritative for work state; chat is not a command execution trust boundary.
