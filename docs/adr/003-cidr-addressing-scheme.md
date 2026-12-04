1. **Context:** We need a VPC address space supporting public endpoints (Coordinator/bastion) and private internal nodes (shards, replication replicas) across multiple Availability Zones, with room to scale horizontally in Milestone 5.

2. **Decision:** Allocate `10.0.0.0/16` (65,536 IPs) to the VPC, partitioned into `/24` subnets (251 usable IPs each):
   - `10.0.1.0/24` — Public Subnet A (`us-east-1a`)
   - `10.0.2.0/24` — Public Subnet B (`us-east-1b`)
   - `10.0.10.0/24` — Private Subnet A (`us-east-1a`)
   - `10.0.11.0/24` — Private Subnet B (`us-east-1b`)
   - `10.0.20.0/23` — Reserved for future data/replication tier expansion.

3. **Rejected Alternatives:**
   - *Small VPC block (`10.0.0.0/24` split into `/28` subnets):* Only 11 usable IPs per subnet; too restrictive once autoscaling and multi-replica shards are added.
   - *Default VPC (`172.31.0.0/16`):* Lacks explicit IaC control and mixes our lab resources with default AWS account resources.

4. **Consequences:** Clean, non-overlapping octets (`1.x`/`2.x` = public, `10.x`/`11.x` = private) make routing tables and security group rules easy to audit visually during the defense.