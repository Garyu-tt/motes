# Roadmap

Acceptance milestones, not dates. [R05 status](STATUS.md).

1. **Review R06 federation:** check identity separation, ordered bounded rounds, transcript persistence and replay behavior on its own branch before treating it as default functionality.
2. **Qualify provider transports individually:** pin endpoint/model assumptions, verify authorized requests and error behavior, and retain quota/budget boundaries. Candidate configurations do not prove live service compatibility.
3. **Exercise trusted node operation:** verify provisioning, tunnel setup, lease expiry, revocation and interrupted workers across explicitly selected hosts. Preserve the current restricted capability until new execution contracts are reviewed.
4. **Integrate the native framework:** build the pinned CppMicroServices lifecycle target, then add a narrow administrative/scheduling bridge with component license review. Python tests alone do not accept native code.
5. **Expand workflows with evidence:** keep bounded tasks, owner acceptance, source/artifact provenance and explicit failure states. Biological models, GPU execution and other ecosystem services need separate contracts and qualification.

The broader [R01 architecture](../architecture.md) remains a proposal map. It is not a list of completed features. [Open integration PR](https://github.com/Garyu-tt/motes/pull/1).
