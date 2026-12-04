# Milestone 1 — Service Quotas & Milestone 2 Monthly Budget

---

## 1. AWS Service Quotas & Sandbox Hard Limits

Queried via `aws service-quotas list-service-quotas` in `us-east-1` and cross-referenced against AWS Academy Learner Lab guardrails:

| Resource / Quota | AWS Account Quota | AWS Academy Sandbox Limit | Milestone 2+ Impact |
| :--- | :--- | :--- | :--- |
| **Running On-Demand Standard EC2** | `256` vCPUs | **Max 9 concurrent EC2 instances** (32 vCPUs total) | **Primary bottleneck:** M2 needs 3 nodes (1 Coordinator + 2 Shards), which fits easily. M3 (2 shards × 3 replicas + 1 Coordinator = 7 nodes) leaves only 2 spare instances for M5 autoscaling. |
| **EC2 Instance Families / Sizes** | Standard On-Demand | Restricted to **`nano`, `micro`, `small`, `medium`, `large`** | Limits vertical scaling; shards must scale horizontally across small nodes. |
| **EC2-VPC Elastic IPs (EIPs)** | `5` per region | `5` per region | **Restrictive:** Cannot assign EIPs to every private shard; only the public Coordinator/bastion may use an EIP, while private shards rely on private IPs. |
| **VPCs per Region** | `5` per region | `5` per region | Sufficient (1 default VPC + 1 `kv-store-vpc` = 2 used). |
| **NAT Gateways per AZ / VPC** | `5` per AZ / VPC | Allowed, but cost-prohibitive | Omitted in M1/M2 to preserve sandbox credits. |
| **Allowed Regions** | Global | **`us-east-1` and `us-west-2` only** | All stacks must remain pinned to `us-east-1`. |

---

## 2. Milestone 2 Monthly Budget Estimate (2 Shards + 1 Coordinator)

Assuming a continuous 30-day month (**730 hours**) in `us-east-1` with **1 Coordinator node** and **2 Shard nodes** (3 nodes total):

| Component | Specification | Unit Pricing (`us-east-1`) | Monthly Cost (24/7) |
| :--- | :--- | :--- | :--- |
| **Compute (Coordinator + 2 Shards)** | `3 × t3.micro` (2 vCPU, 1 GiB RAM) | `$0.0104 / hour` per instance | **$22.78** |
| **Block Storage (EBS)** | `3 × 20 GB gp3` volumes | `$0.08 / GB-month` | **$4.80** |
| **Networking & Observability** | Intra-VPC traffic + basic CloudWatch metrics | Estimated baseline | **~$3.00** |
| **NAT Gateway (Omitted)** | `0 × NAT Gateway` (excluded per ADR-003/M1 scope) | `$0.045 / hour` (`$32.85/mo` if added) | **$0.00** |
| **Total Estimated Monthly Cost** | | | **~$30.58 / month** |

---

## 3. Comparison Against Sandbox Credit Ceiling

* **Sandbox Credit Ceiling:** **$50.00 – $100.00** total for the entire course duration.
* **Risk Analysis:**
  * Running the 3-node Milestone 2 cluster 24/7 (`~$30.58/mo`) would consume **31% to 61%** of the entire semester budget in a single month—and adding a single NAT Gateway (`+$32.85/mo`) would double the burn rate to **`~$63.43/mo`**, exhausting a $50 sandbox in under 3 weeks.
* **Cost-Control Strategy:**
  1. Omit NAT Gateways in Milestone 1–2 (use public subnet Coordinator/bastion or VPC Gateway Endpoints for S3 in later milestones).
  2. Stop EC2 instances or delete the `app-stack` via CloudFormation (`aws cloudformation delete-stack`) between development and testing sessions, reducing actual spend to **<$5.00/month**.