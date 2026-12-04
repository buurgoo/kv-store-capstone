# Milestone 1 — IAM & `LabRole` Dissection

**Account ID:** `666412007862`  
**Active Session Identity:** `arn:aws:sts::666412007862:assumed-role/voclabs/user5651527=ddushynska@kse.org.ua`  
**Primary Region:** `us-east-1`

---

## 1. Discovery Methodology
Permissions and boundaries were verified using three methods:
1. **AWS CLI Inspection (`aws iam get-role`, `list-roles`, `list-attached-role-policies`, `list-role-policies`)**
2. **AWS IAM Policy Simulator CLI (`aws iam simulate-principal-policy`)**
3. **CloudFormation Template Validation (`aws cloudformation validate-template`)**

---

## 2. Key Finding: `LabRole` vs. Provisioned Sandbox Roles
Attempting to inspect `LabRole` directly returned `NoSuchEntity`:
```powershell
aws iam get-role --role-name LabRole
# An error occurred (NoSuchEntity) when calling the GetRole operation: The role with name LabRole cannot be found.
```

Listing all IAM roles (`aws iam list-roles`) revealed that this specific AWS Academy Cloud Architecting sandbox uses **`voclabs`** for human/CLI console sessions and provisions workload-specific roles instead of a single generic `LabRole`:

| Role Name | Trust Principal | Attached / Inline Policies | Purpose in Capstone |
| :--- | :--- | :--- | :--- |
| **`voclabs`** | Vocareum federated session | Hidden (protected by explicit deny on `iam:GetRole`) | Active CLI & Console deployment role |
| **`EMR_EC2_DefaultRole`** | `ec2.amazonaws.com` | Managed: `AmazonElasticMapReduceforEC2Role` | EC2 Instance Profile role for M2–M5 compute nodes |
| **`lambda-run-role`** | `lambda.amazonaws.com` | Inline: `lambda-execution-policy` | Serverless execution role for M3–M5 workers/agents |
| **`myBasicLambdaRole` / `myS3Role`** | Service principals | Pre-provisioned lab policies | Auxiliary module roles |

---

## 3. Allowed vs. Denied Actions

### A. Active Session Role (`voclabs`)
Direct policy inspection of `voclabs` is blocked by an explicit deny (`User ... is not authorized to perform: iam:GetRole on resource: role voclabs with an explicit deny in an identity-based policy`). However, `aws iam simulate-principal-policy` against `arn:aws:iam::666412007862:role/voclabs` confirmed:

| Action | Simulation Decision | Sandbox Impact |
| :--- | :--- | :--- |
| `ec2:CreateVpc` | `allowed` | Can provision isolated VPCs, subnets, IGWs, and route tables |
| `ec2:RunInstances` | `allowed` | Can launch EC2 instances for Coordinator and shards (up to `.large`) |
| `s3:CreateBucket` | `allowed` | Can create buckets for replication logs, backups, and snapshots |
| `iam:CreateRole` | `implicitDeny` | Cannot create new IAM roles (`infra/iam-deliverable.yaml` cannot be deployed) |
| `iam:CreateUser` | `implicitDeny` | Cannot create persistent IAM users or static access keys |

### B. EC2 Workload Role (`EMR_EC2_DefaultRole`)
Simulating `arn:aws:iam::666412007862:role/EMR_EC2_DefaultRole` confirmed what EC2 instances can do when launched with this pre-existing instance profile:

| Action | Simulation Decision | Architectural Implication |
| :--- | :--- | :--- |
| `s3:PutObject` | `allowed` | Shard nodes can write WAL/event logs and snapshots to S3 in M3/M4 |
| `dynamodb:PutItem` | `allowed` | Nodes can access managed DynamoDB tables if needed |
| `ec2:RunInstances` | `implicitDeny` | Compromised shard nodes cannot spawn additional EC2 instances |
| `iam:CreateUser` | `implicitDeny` | No privilege escalation from EC2 workloads |

---

## 4. Unattached Read-Only IAM Deliverable (`infra/iam-deliverable.yaml`)
Because `iam:CreateRole` and `iam:CreatePolicy` are denied in the sandbox, `KVStoreReadOnlyAuditorPolicy` and `KVStoreReadOnlyAuditorRole` are delivered as an unattached CloudFormation template:
* **What it does:** Grants read-only `Describe*`, `Get*`, and `List*` access across `ec2`, `s3`, `cloudformation`, and `cloudwatch`, paired with explicit `Deny` statements on mutating actions (`ec2:RunInstances`, `ec2:TerminateInstances`, `s3:PutObject`, `s3:DeleteObject`, `cloudformation:CreateStack`, `cloudformation:DeleteStack`).
* **Why the sandbox refuses deployment:** AWS Academy restricts `iam:CreatePolicy` and `iam:CreateRole` to prevent students from creating persistent IAM principals or escalating privileges beyond the Vocareum sandbox boundary.