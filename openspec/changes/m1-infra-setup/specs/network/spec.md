# Network & IAM Specification (Milestone 1)

## Requirement: VPC Isolation and Subnet Topology
The infrastructure stack SHALL provision a VPC with CIDR `10.0.0.0/16` spanning at least two Availability Zones.
- **Scenario: Public Subnet Routing**
  - WHEN a resource is deployed into a public subnet (`10.0.1.0/24` or `10.0.2.0/24`)
  - THEN it SHALL receive a public IPv4 address on launch and route `0.0.0.0/0` traffic through an attached Internet Gateway.
- **Scenario: Private Subnet Isolation**
  - WHEN a resource is deployed into a private subnet (`10.0.10.0/24` or `10.0.11.0/24`)
  - THEN it SHALL NOT receive a public IPv4 address and its route table SHALL contain only local VPC routes (`10.0.0.0/16`).

## Requirement: Unattached Read-Only IAM Templates
The repository SHALL define a read-only IAM policy and an assumable IAM role in IaC.
- **Scenario: Sandbox Boundary Compliance**
  - WHEN validating the IAM template
  - THEN the policy SHALL grant only `Describe*`, `Get*`, and `List*` actions with zero write or delete permissions, and SHALL remain excluded from live stack deployment.