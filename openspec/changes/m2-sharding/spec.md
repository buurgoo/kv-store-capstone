# Horizontal Sharding Specification (Milestone 2)

## Requirement: Table Registration & Record CRUD
The Coordinator SHALL expose a REST API for registering table schemas and performing `CREATE`, `READ`, `EXISTS`, and `DELETE` operations on key-value items.
- **Scenario: Key Routing & Lifecycle**
  - WHEN a client creates, reads, checks (`HEAD`), or deletes a key in a registered table
  - THEN the Coordinator SHALL compute `blake2b-64("{table_name}:{key}")`, select the clockwise successor vnode on the ring, and proxy the operation to the owning shard.

## Requirement: Dynamic Shard Membership
Shard nodes SHALL register themselves with the Coordinator upon startup without manual Coordinator restarts.
- **Scenario: Shard Registration**
  - WHEN a shard starts and sends `POST /cluster/shards/register` with its `shard_id` and `address`
  - THEN the Coordinator SHALL insert 128 virtual nodes into the ring and immediately begin routing matching keys to that shard.
