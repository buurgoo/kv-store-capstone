# ADR-004: API Protocol and Format

1. **Context:** Clients, automated test suites, and YCSB benchmark runners need a clean, language-agnostic interface to register tables and perform CRUD + `EXISTS` operations on the Coordinator, while the Coordinator communicates internally with shards.

2. **Decision:** Use **REST/JSON over HTTP/1.1** (implemented with FastAPI and `httpx`) for both external client APIs and internal Coordinator-to-Shard RPCs, mapping `EXISTS` directly to HTTP `HEAD` (`200 OK` vs. `404 Not Found`).

3. **Rejected Alternatives:**
   - *gRPC / Protocol Buffers:* Lower serialization overhead and binary framing, but requires generating client stubs for YCSB/PowerShell demos and makes live packet/payload inspection harder during oral defense walkthroughs.
   - *GraphQL:* Adds query-parsing complexity unnecessary for simple primary-key lookups.

4. **Consequences:** Human-readable JSON payloads and standard HTTP status codes simplify debugging, curl/PowerShell verification, and OpenAPI documentation, at the minor cost of higher text serialization overhead than Protobuf.
