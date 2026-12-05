# ADR-013: Autoscaling Metric, Thresholds, and Cooldown Policy

## Status
Accepted

## Context
In Milestone 3, enabling synchronous quorum replication (`N=3, W=2, R=2`) increased Workload A p99 latency from `2.72 ms` to `78.90 ms` while CPU utilization remained low due to network and SQLite `fsync` I/O waits.

## Decision
Trigger horizontal scale-out from 2 shards to 3 shards when Coordinator `p99` request latency exceeds **50 ms** (or sustained throughput exceeds **35 ops/sec**) for **30 seconds**, enforced with a **120-second cooldown** and a hard upper bound of **3 shards (9 replica nodes)**.

## Consequences
- **Positive:** Scaling reacts directly to user-facing tail latency SLO breaches and stays within the AWS Academy 9-instance limit.
- **Negative:** Brief latency spikes above 50 ms must persist for 30s before triggering scale-out, delaying reaction to sudden flash crowds.