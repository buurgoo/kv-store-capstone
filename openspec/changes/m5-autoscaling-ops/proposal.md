# OpenSpec Proposal: Milestone 5 — Elastic Autoscaling, Live Key Rebalancing & Ops Agent

## Summary
Introduce horizontal shard scaling (2 to 3 replicated shards) triggered by Coordinator p99 latency SLO breaches, zero-downtime background key migration across the consistent hashing ring, standardized `/version` endpoints, and a human-in-the-loop Ops Agent that diagnoses Prometheus metrics and proposes remediation commands.

## Goals
1. Expose `/version` alongside `/health` on Coordinator and Shard nodes.
2. Add an on-demand `shard-3` replica set (`N=3, W=2, R=2`) via Docker Compose `scale-out` profile and CloudFormation ASG.
3. Implement non-blocking background key rebalancing (`POST /cluster/rebalance`) preserving Last-Write-Wins timestamps.
4. Build an advisory Ops Agent (`src/ops_agent/agent.py`) requiring explicit operator approval (`--approve`) before mutating topology.