# ADR-009: Log Structure and Ordering Guarantees

1. **Context:** Replicas applying concurrent `PUT` and `DELETE` mutations can diverge if operations are applied out of order or re-applied on retries.
2. **Decision:** Use an **append-only SQLite write-ahead operation log (`oplog`)** on the shard leader that assigns a strictly monotonic 64-bit integer `offset` (`AUTOINCREMENT`) serialized under an async `write_lock`.
3. **Rejected Alternatives:**
   - *Wall-clock timestamps:* Vulnerable to clock skew across nodes and collisions under high concurrency.
   - *Unordered message broadcast:* Could apply an older `PUT` over a newer `DELETE` if network packets reorder.
4. **Consequences:** Total ordering per shard is guaranteed, and followers enforce idempotency by skipping any incoming entry where `offset <= last_applied_offset`.