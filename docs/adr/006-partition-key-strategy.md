# ADR-006: Partition Key Strategy

1. **Context:** The key-value store must support multiple isolated tables on the same shared cluster without key collisions across tables, and determine which shard owns each record.

2. **Decision:** Construct the routing key as a composite string **`"{table_name}:{partition_key}"`** before hashing onto the consistent hash ring. Each shard stores `(table_name, pk, value)` with a composite primary key `(table_name, pk)` in SQLite.

3. **Rejected Alternatives:**
   - *Hashing `partition_key` alone:* Causes identical keys in different tables (e.g., `users:100` and `orders:100`) to always collide on the same ring token, creating correlated hot spots if multiple tables use sequential IDs.
   - *Table-per-shard isolation:* Wastes resources and prevents large tables from utilizing the full cluster's storage and IOPS.

4. **Consequences:** All tables share cluster capacity uniformly, identical IDs across different tables hash independently across the ring, and extending the schema with an optional `sort_key` in future iterations keeps all items sharing a `(table_name, partition_key)` co-located on the same physical shard.
