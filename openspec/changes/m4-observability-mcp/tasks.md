# Milestone 4 Implementation Tasks

- [ ] 1. Implement Prometheus RED/lag/key-count metrics and `X-Trace-ID` structured logging in `src/common/observability.py`.
- [ ] 2. Add `timestamp_us` versioning and Last-Write-Wins (LWW) resolution to `src/shard/app.py` and `src/coordinator/app.py`.
- [ ] 3. Configure Prometheus scraping, alert rules (`KVNodeDown`, `HighP99Latency`, `HighReplicationLag`), and Grafana in `monitoring/` and `docker-compose.yml`.
- [ ] 4. Build and verify the MCP server (`src/mcp_server/server.py`) exposing `kv_exists`, `kv_create`, `kv_read`, and `kv_delete`.
- [ ] 5. Document SLOs, MCP authorization boundaries, and AI design review in `docs/milestone-4/`.
