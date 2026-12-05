# Milestone 2 Implementation Tasks

- [x] 1. Define OpenAPI REST specification (`docs/api/openapi.yaml`) and mandatory ADRs (004–006).
- [x] 2. Implement Shard storage service (`src/shard/app.py`) with SQLite persistence and auto-registration.
- [x] 3. Implement Consistent Hash Ring (`src/coordinator/ring.py`) and Coordinator API (`src/coordinator/app.py`).
- [x] 4. Verify CRUD + `EXISTS` routing locally across `shard-1` and `shard-2` via Docker Compose.
- [x] 5. Define layered CloudFormation stack (`infra/app.yaml`) and GitHub Actions CI/CD workflow (`.github/workflows/deploy.yml`).
- [x] 6. Execute YCSB Workload A baseline benchmark (`scripts/ycsb_benchmark.py`) and document results.
