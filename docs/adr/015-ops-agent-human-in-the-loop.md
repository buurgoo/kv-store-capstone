# ADR-015: Ops Agent Human-in-the-Loop Autonomy Boundary

## Status
Accepted

## Context
Autonomous remediation agents can prevent prolonged outages, but unchecked auto-scaling or container restarts risk thrashing and quota exhaustion in AWS Academy.

## Decision
Implement `src/ops_agent/agent.py` as an advisory diagnostic agent that queries Prometheus (`up`, `p99` latency, `kv_shard_keys_total`) and outputs prioritized action proposals, executing cluster mutations only when invoked with an explicit operator `--approve` flag.

## Consequences
- **Positive:** Eliminates runaway scale-out loops while accelerating root-cause triage during incidents.
- **Negative:** Requires human operator confirmation before rebalancing or provisioning `shard-3`.