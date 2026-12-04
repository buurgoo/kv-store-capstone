1. **Context:** Across Milestones 1–5, the networking layer remains relatively static, while compute nodes, replication logs, and autoscaling groups change frequently.

2. **Decision:** Use **layered stacks** — separate the `network-stack` (VPC, subnets, IGW, route tables) from future `app-stack` resources (Coordinator, shards, monitoring). Export subnet and VPC IDs as stack outputs.

3. **Rejected Alternatives:**
   - *Single monolithic stack:* Faster to write initially, but modifying or tearing down compute nodes in M2–M5 risks recreating the VPC and invalidating IP and security group references.

4. **Consequences:** Slightly more boilerplate is required to pass outputs between stacks, but this provides safer isolation and faster iterative deployments in later milestones.