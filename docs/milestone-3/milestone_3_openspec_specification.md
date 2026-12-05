# Replication & Quorum Specification (Milestone 3)

## Requirement: Replica Set Durability and Offset Resync
Each shard SHALL maintain $N \ge 3$ replicas (1 leader and $\ge 2$ followers) backed by an append-only operation log.
- **Scenario: Durable Quorum Write ($W=2$)**
  - WHEN a `CREATE` or `DELETE` request reaches a shard leader
  - THEN the leader SHALL append the entry with a monotonic `offset`, replicate it to followers, and commit only after receiving at least $W=2$ durable acknowledgments (including itself).
- **Scenario: Incremental Follower Catch-Up on Restart**
  - WHEN a follower restarts after missing writes
  - THEN it SHALL query `GET /internal/log?from_offset=<last_applied_offset>` from its leader and idempotently apply only missing entries.

## Requirement: Quorum Reads ($R + W > N$) and Load Distribution
The Coordinator SHALL distribute reads across all active replicas of a shard using $R=2$.
- **Scenario: Consistent Quorum Read**
  - WHEN a `READ` or `EXISTS` request arrives at the Coordinator
  - THEN the Coordinator SHALL query $R=2$ replicas for that shard and return the record with the highest monotonic `version`.