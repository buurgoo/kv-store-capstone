# Milestone 1 — AI Architecture Design Review

**Reviewed Artifacts:** `infra/network.yaml`, `infra/iam-deliverable.yaml`, `docs/adr/001-003`  
**Reviewer Model:** Gemini (Architecture Critique Session)

---

## 1. AI Critique Transcript

> **Prompt:** Review `infra/network.yaml`, `infra/iam-deliverable.yaml`, and our Milestone 1 ADRs for architectural gaps, security risks, and AWS best-practice trade-offs for a distributed key-value store running in an AWS Academy sandbox.
>
> **AI Reviewer Findings:**
> 1. **No Outbound Internet Path for Private Subnets (Missing NAT Gateway / VPC Endpoints):** `PrivateRouteTable` only has a local `10.0.0.0/16` route. In Milestone 2+, shard nodes placed in `PrivateSubnetA` and `PrivateSubnetB` will fail to pull OS security patches, container images, or write replication logs to S3.
> 2. **Overly Broad Trust Policy Principal in `iam-deliverable.yaml`:** `ReadOnlyAuditorRole` sets `Principal: AWS: arn:aws:iam::${TrustedAccountId}:root`, which delegates role assumption authority to any IAM user/role in the trusted account that has `sts:AssumeRole` permissions, rather than restricting it to a specific principal ARN or requiring an `ExternalId`.
> 3. **Missing VPC Flow Logs & Network ACL Hardening:** `network.yaml` relies solely on default NACLs and omits VPC Flow Logs, leaving east-west traffic between public Coordinator nodes and private shard nodes unmonitored at the network layer.
> 4. **Hardcoded Subnet CIDRs vs. `Fn::Cidr` Dynamic Calculation:** `PublicSubnetA` through `PrivateSubnetB` hardcode `10.0.1.0/24`–`10.0.11.0/24` even though `VpcCidr` is parameterized (`10.0.0.0/16`). Changing `VpcCidr` to `172.16.0.0/16` would cause stack creation to fail due to out-of-range subnet CIDRs.

---

## 2. Student Architectural Response (Accept / Refute)

### Point 1: Missing NAT Gateway for Private Subnets — **REFUTED (for M1/M2) with Planned Mitigation**
* **Decision:** Refute adding a NAT Gateway.
* **Argument:** A single NAT Gateway in `us-east-1` costs `$0.045/hour` (`$32.85/month` before data processing), which exceeds the entire `$30.58/month` compute and storage budget of our 3-node Milestone 2 cluster and would rapidly exhaust our `$50–$100` AWS Academy semester credit ceiling.
* **Future Mitigation:** For Milestone 3 S3 replication logs, we will use a **VPC Gateway Endpoint for Amazon S3** (`AWS::EC2::VPCEndpoint`), which provides private S3 access at **$0.00/hour** without exposing private shards to the internet.

### Point 2: Broad `:root` Trust Principal in `ReadOnlyAuditorRole` — **ACCEPTED**
* **Decision:** Accept the critique for production hardening.
* **Argument:** Using `:root` in a trust policy delegates access control to the external account's IAM administrators and omits `sts:ExternalId`, exposing the role to the "confused deputy" problem if shared with a third-party auditing tool. In a production deployment outside the sandbox, `TrustedAccountId` should be replaced with a specific role ARN (`arn:aws:iam::<Account>:role/<AuditorPrincipal>`) and paired with a `Condition` block checking `sts:ExternalId`.

### Point 3: Hardcoded Subnet CIDRs Despite Parameterized `VpcCidr` — **ACCEPTED (Design Trade-Off Explained)**
* **Decision:** Acknowledge the coupling while preserving explicit CIDRs per **ADR-003**.
* **Argument:** The AI reviewer is technically correct that changing `VpcCidr` without updating subnet blocks would fail CloudFormation validation. However, per **ADR-003**, keeping human-readable octets (`10.0.1.0/24` for public, `10.0.10.0/24` for private) makes security group auditing and oral walkthroughs significantly clearer than opaque `Fn::Cidr` index math. If `VpcCidr` is ever changed, subnet blocks should be parameterized alongside it rather than computed dynamically.