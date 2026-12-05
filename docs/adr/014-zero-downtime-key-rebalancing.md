# ADR-014: Zero-Downtime Background Key Rebalancing

## Status
Accepted

## Context
Adding `shard-3` shifts roughly one-third of virtual node ranges on the consistent hashing ring. Stopping writes during data migration would violate our `99.5%` availability SLO.

## Decision
Update the Coordinator ring immediately when `shard-3` registers so new writes route directly to `shard-3`, while an asynchronous background task (`POST /cluster/rebalance`) scans existing shard leaders (`/internal/keys`), copies keys newly owned by `shard-3` with their original LWW `timestamp_us`, and deletes the old copy only after `W=2` quorum confirmation.

## Consequences
- **Positive:** Zero write downtime during scale-out and minimal key movement (~33%) via consistent hashing.
- **Negative:** Concurrent updates to a migrating key during the scan window require LWW timestamp preservation to prevent stale overwrites.