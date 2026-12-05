# ADR-012: MCP Server Authorization and Agent Action Boundaries

1. **Context:** Exposing our key-value store to AI agents via Model Context Protocol (MCP) introduces risks of unauthorized data deletion, schema tampering, and indirect prompt injection from stored values.

2. **Decision:**
   - **Exposed Tools:** `kv_exists`, `kv_read`, `kv_create`, and `kv_delete`.
   - **Explicitly Excluded:** Administrative cluster endpoints (`/cluster/shards/register`), internal replication logs (`/internal/log`), and arbitrary table creation outside the allowlist.
   - **Authorization & Scoping:** Require a pre-shared `MCP_API_KEY` validated on every tool invocation, and enforce a strict table allowlist (`ALLOWED_TABLES=agent_sandbox,agent_notes`) so agents cannot read or delete production/benchmark tables (`ycsb`, `users`).

3. **Rejected Alternatives:**
   - *Read-only MCP access (blocking `kv_delete` and `kv_create`):* Rejected because the milestone requires CRUD capabilities (`EXISTS`/`CREATE`/`READ`/`DELETE`), which we safely bound via table isolation instead.
   - *Unauthenticated local stdio assumption:* Rejected because networked SSE/HTTP MCP transports require explicit credential checks.

4. **Consequences:** Agents can autonomously manage state inside dedicated sandbox tables while core system tables and cluster topology remain completely isolated from prompt-injected tool calls.
