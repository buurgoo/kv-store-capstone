# Distributed Key-Value Store ("Light" DynamoDB) — Cloud Architectures Capstone

A distributed, horizontally sharded key-value store built iteratively across 5 milestones and deployed inside an AWS Academy sandbox environment.

---

## Milestone 1: Infrastructure Setup & IAM Sandbox Analysis

### Repository Structure
```text
├── docs/
│   ├── adr/
│   │   ├── 001-choice-of-iac-tool.md
│   │   ├── 002-stack-layout.md
│   │   └── 003-cidr-addressing-scheme.md
│   └── milestone-1/
│       ├── ai-critique.md
│       ├── labrole-analysis.md
│       ├── quotas-and-budget.md
│       └── recreatability.md
├── infra/
│   ├── iam-deliverable.yaml   # Unattached read-only policy & role (cannot deploy in sandbox)
│   └── network.yaml           # Base VPC, public/private subnets, IGW, and route tables
└── openspec/
    └── changes/
        └── m1-infra-setup/
            ├── proposal.md
            ├── spec.md
            └── tasks.md
```

---

## Prerequisites
* AWS CLI v2 configured with active AWS Academy Learner Lab temporary credentials (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`)
* Target region set to `us-east-1`

---

## How to Bring Up the Infrastructure

1. **Validate the unattached IAM deliverable (do not deploy):**
   ```powershell
   aws cloudformation validate-template --template-body file://infra/iam-deliverable.yaml
   ```

2. **Deploy the base VPC network stack:**
   ```powershell
   aws cloudformation deploy `
     --stack-name kv-store-network `
     --template-file infra/network.yaml
   ```

---

## How to Verify

1. **Inspect stack outputs (`VpcId`, `PublicSubnets`, `PrivateSubnets`):**
   ```powershell
   aws cloudformation describe-stacks `
     --stack-name kv-store-network `
     --query "Stacks[0].Outputs"
   ```

2. **Verify subnet public IP assignment (`True` for public, `False` for private):**
   ```powershell
   $VPC_ID = aws cloudformation describe-stacks --stack-name kv-store-network --query "Stacks[0].Outputs[?OutputKey=='VpcId'].OutputValue" --output text

   aws ec2 describe-subnets `
     --filters "Name=vpc-id,Values=$VPC_ID" `
     --query "Subnets[*].{Name:Tags[?Key=='Name']|[0].Value,CIDR:CidrBlock,AZ:AvailabilityZone,PublicIP:MapPublicIpOnLaunch}" `
     --output table
   ```

3. **Verify route table isolation (only `kv-store-public-rt` routes `0.0.0.0/0` to the IGW):**
   ```powershell
   aws ec2 describe-route-tables `
     --filters "Name=vpc-id,Values=$VPC_ID" `
     --query "RouteTables[*].{Name:Tags[?Key=='Name']|[0].Value,Routes:Routes[*].{Dest:DestinationCidrBlock,Target:GatewayId}}" `
     --output json
   ```

---

## How to Tear Down

To avoid consuming sandbox credits when not actively testing:
```powershell
aws cloudformation delete-stack --stack-name kv-store-network
aws cloudformation wait stack-delete-complete --stack-name kv-store-network
```

---

## Changelog
* **Milestone 1:** Initialized OpenSpec change proposal and ADRs (001–003); dissected AWS Academy sandbox IAM roles (`voclabs`, `EMR_EC2_DefaultRole`); authored unattached read-only IAM policy/role template; deployed and benchmarked recreatable multi-AZ VPC network stack (`32.83s` teardown / `37.98s` creation).