# ADR-012: MCP Server Tool Exposure and Agent Authorization Boundaries

1. **Context:** AI agents need programmatic read/write access to the distributed key-value store via the Model Context Protocol (MCP), but unrestricted access to administrative endpoints or production tables poses severe security and prompt-injection risks.

2. **Decision:** Implement an MCP server (`src/mcp_server/server.py`) exposing exactly four record-level tools: `kv_create`, `kv_read`, `kv_exists`, and `kv_delete`. Enforce a two-layer security boundary:
   - **Authentication:** Every tool call validates `api_key` against `MCP_API_KEY`.
   - **Table Allowlisting:** Operations are strictly restricted to `ALLOWED_TABLES` (`agent_sandbox`, `agent_notes`). Administrative endpoints (`/tables` DDL creation/deletion and `/cluster/shards/register`) are completely withheld from the MCP surface.

3. **Rejected Alternatives:**
   - *Exposing raw HTTP proxy or full Coordinator API to the agent:* Allows an agent (or a prompt-injected payload) to register rogue shard nodes or overwrite benchmark/application tables (`ycsb`, `users`).
   - *Read-only MCP exposure (withholding `kv_create` and `kv_delete`):* Prevents agents from maintaining working scratchpad state or cleaning up temporary keys during multi-step reasoning tasks.

4. **Consequences:** AI agents can safely create, check, read, and delete records inside isolated scratchpad tables (`agent_sandbox`, `agent_notes`) while core system tables and cluster topology remain protected against unauthorized mutation or prompt-injection blast radius.