# R01 architecture

Control plane: admin UI → authenticated API → durable registry/task ledger → plugin runtime (CppMicroServices). Workers advertise capability manifests and heartbeats; scheduler matches jobs to resources, never grants agents arbitrary host control. Start with one existing GPU node; separate control plane and execution interfaces so workers can move later via EmergMesh.

## Modules and rollout
- Core: service discovery, manifest/API negotiation, lifecycle, events; native CppMicroServices host after verified build.
- Agents: independent passports, capabilities, skills, medals, availability, provider/model bindings, memory pointers; one key/account may correspond to one agent. Support local models, API providers, Dots, manual agents.
- Colony: equal participants, shared board, atomic reservation and lease, release/retry, review before acceptance; manager is sole authorized administrative executor. Cycle acceptance → development.
- Channels: Telegram user + manager bot, Slack bridge, opt-in group onboarding, button UI, deduplicated message IDs, independent chats and shared decision ledger.
- Nodes: heartbeat, CPU/RAM/GPU/VRAM, capacity, health, leases; use EmergMesh adapters and no hardcoded hosts.
- Workflows: typed DAG with retries, input/output artifacts, hashes, immutable run IDs, audit, manual review, reproducibility. No autonomous recursive fanout or infinite retries.
- Voice: STT, translation, TTS, voice conversion with consent, shared backend and optional Windows client.
- Integrations: GitHub, storage, MCP, existing AI3D Lab and GENESIS. Secrets outside Git, vault references only, least privilege per agent.
- Admin UI: overview, agents, providers, nodes, tasks, pipelines, integrations, audit, settings. R01 registry only; not a running swarm.

## First pipeline: destructive voxel organism
1. Import anatomical reference and coordinate system; label provenance and synthetic inputs.
2. Create one sparse spatial grid with exclusive tissue ownership, explicit boundary and allowed-contact rules.
3. Fit shell, skeletal/support structures, cavities and reserved corridors before organs.
4. Generate organ signed-distance fields / masks; constrain size, anchors, containment and minimum clearance; iteratively resolve collisions with a global energy function. Reject impossible placements rather than hide overlaps.
5. Route vessels, axons, ducts through allowed material using weighted A*/distance fields, preserving branch topology and diameter; separate centerline graph from voxel occupancy. Reserve crossing and junction semantics explicitly.
6. Fill remaining tissue, validate overlaps, holes, connectivity, attachment and organ volumes. Repeat with bounded repair budget; retain failure artifacts.
7. Map connectome segments/synapses to spatial cells; damage events update graph connectivity and physics; do not equate voxel count with neuron count.
8. Export VOX/GLB, tissue labels and graph with run provenance. Test loss of a sensor/axon/motor circuit without hardcoded behavioral reactions. Avoid pretending anatomical or neural simulation is biologically validated.

First demo: synthetic fly, not a reconstructed biological Drosophila. Reference import is a separate stage.
