# Change Proposal: Milestone 1 — Infrastructure Setup

## Why
Before building the distributed key-value store, we need an isolated, reproducible AWS network environment and a clear understanding of AWS Academy sandbox IAM boundaries.

## What Changes
- **Network Stack (`infra/network.*`):** Provision a dedicated VPC with public and private subnets across two Availability Zones, an Internet Gateway, and isolated route tables.
- **IAM Deliverables (`infra/iam-deliverable.*`):** Define a least-privilege read-only IAM policy and assumable role in IaC (unattached due to sandbox IAM creation restrictions).
- **Documentation (`docs/milestone-1/`):** Record `LabRole` permission analysis, AWS service quota limits, Milestone 2 monthly cost estimates, and IaC teardown/recreation benchmarks.

## Out of Scope
- Deploying compute nodes (Coordinator or shards) — deferred to Milestone 2.
- Provisioning a NAT Gateway (omitted to preserve sandbox credits).