# Tasks: Milestone 5

- [x] Commit OpenSpec (`proposal.md`, `spec.md`, `tasks.md`) and ADRs (`013`–`015`).
- [ ] Add `/version` and `/internal/keys` to `src/shard/app.py`.
- [ ] Add `/version` and background rebalancing (`POST /cluster/rebalance`) to `src/coordinator/app.py`.
- [ ] Configure `shard-3` (`scale-out` profile) in `docker-compose.yml` and `monitoring/prometheus.yml`.
- [ ] Implement `src/ops_agent/agent.py` with human-in-the-loop approval gate.
- [ ] Verify zero-downtime key migration and capture M2 -> M3 -> M5 YCSB benchmark progression.