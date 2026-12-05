# MILESTONE 1

## 1. IAM Role Discovery & Inspection

### Check for `LabRole`
*Note: Returned `NoSuchEntity`.*

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam get-role --role-name LabRole
aws: [ERROR]: An error occurred (NoSuchEntity) when calling the GetRole operation: The role with name LabRole cannot be found.
```

### List IAM Roles (Full Table)

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam list-roles --output table
```

| Field | Value |
| :--- | :--- |
| **Arn** | `arn:aws:iam::666412007862:role/aws-service-role/autoscaling.amazonaws.com/AWSServiceRoleForAutoScaling` |
| **CreateDate** | `2024-11-02T15:12:51+00:00` |
| **Description** | Default Service-Linked Role enables access to AWS Services and Resources used or managed by Auto Scaling |
| **MaxSigninSessionDuration** | `3600` |
| **MaxSessionDuration** | `3600` |
| **Path** | `/aws-service-role/autoscaling.amazonaws.com/` |
| **RoleId** | `AROAZWKKAIG3CFOQDYXF7` |
| **RoleName** | `AWSServiceRoleForAutoScaling` |
| **AssumeRolePolicyDocument** | Version: `2012-10-17` (Statement...) |

### Check `voclabs` Role
*Note: `AccessDenied` for `aws iam get-role --role-name voclabs`.*

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam get-role --role-name voclabs
aws: [ERROR]: An error occurred (AccessDenied) when calling the GetRole operation: User: arn:aws:sts::666412007862:assumed-role/voclabs/user5651527=ddushynska@kse.org.ua is not authorized to perform: iam:GetRole on resource: role voclabs with an explicit deny in an identity-based policy. Go to https://us-east-1.console.aws.amazon.com/iam/home?region=us-east-1#/authorization-details/f3jncp0hmn91ewg7f9qcmhb62 for complete details, or call the GetRequestAuthorizationDetails API with the following authorization id: f3jncp0hmn91ewg7f9qcmhb62
```

### List IAM Roles (Summary Query)

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam list-roles --query "Roles[*].{RoleName: RoleName, Arn: Arn}" --output table
```

| Arn | RoleName |
| :--- | :--- |
| `arn:aws:iam::666412007862:role/aws-service-role/autoscaling.amazonaws.com/AWSServiceRoleForAutoScaling` | `AWSServiceRoleForAutoScaling` |
| `arn:aws:iam::666412007862:role/aws-service-role/cloud9.amazonaws.com/AWSServiceRoleForAWSCloud9` | `AWSServiceRoleForAWSCloud9` |
| `arn:aws:iam::666412007862:role/aws-service-role/events.amazonaws.com/AWSServiceRoleForCloudWatchEvents` | `AWSServiceRoleForCloudWatchEvents` |
| `arn:aws:iam::666412007862:role/aws-service-role/elasticache.amazonaws.com/AWSServiceRoleForElastiCache` | `AWSServiceRoleForElastiCache` |
| `arn:aws:iam::666412007862:role/aws-service-role/elasticloadbalancing.amazonaws.com/AWSServiceRoleForElasticLoadBalancing` | `AWSServiceRoleForElasticLoadBalancing` |
| `arn:aws:iam::666412007862:role/aws-service-role/organizations.amazonaws.com/AWSServiceRoleForOrganizations` | `AWSServiceRoleForOrganizations` |
| `arn:aws:iam::666412007862:role/aws-service-role/rds.amazonaws.com/AWSServiceRoleForRDS` | `AWSServiceRoleForRDS` |
| `arn:aws:iam::666412007862:role/aws-service-role/support.amazonaws.com/AWSServiceRoleForSupport` | `AWSServiceRoleForSupport` |
| `arn:aws:iam::666412007862:role/aws-service-role/trustedadvisor.amazonaws.com/AWSServiceRoleForTrustedAdvisor` | `AWSServiceRoleForTrustedAdvisor` |
| *(Additional Roles Listed)* | `EMR_AutoScaling_DefaultRole`, `EMR_DefaultRole`, `EMR_EC2_DefaultRole`, `lambda-run-role`, `myBasicLambdaRole`, `myS3Role`, `vocareum`, `vocareum-voclabs`, `eventbridge` |

### Inspect `EMR_EC2_DefaultRole`

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam get-role --role-name EMR_EC2_DefaultRole
{
    "Role": {
        "Path": "/",
        "RoleName": "EMR_EC2_DefaultRole",
        "RoleId": "AROAZWKKAIG3EBZM3WQBT",
        "Arn": "arn:aws:iam::666412007862:role/EMR_EC2_DefaultRole",
        "CreateDate": "2026-06-17T08:48:22+00:00",
        "AssumeRolePolicyDocument": {
            "Version": "2008-10-17",
            "Statement": [
                {
                    "Sid": "",
                    "Effect": "Allow",
                    "Principal": {
                        "Service": "ec2.amazonaws.com"
                    },
                    "Action": "sts:AssumeRole"
                }
            ]
        },
        "MaxSessionDuration": 3600,
        "MaxSigninSessionDuration": 3600,
        "RoleLastUsed": {}
    }
}

PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam list-attached-role-policies --role-name EMR_EC2_DefaultRole
{
    "AttachedPolicies": [
        {
            "PolicyName": "AmazonElasticMapReduceforEC2Role",
            "PolicyArn": "arn:aws:iam::aws:policy/service-role/AmazonElasticMapReduceforEC2Role"
        }
    ]
}

PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam list-role-policies --role-name EMR_EC2_DefaultRole
{
    "PolicyNames": []
}
```

### Inspect `lambda-run-role`

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam get-role --role-name lambda-run-role
{
    "Role": {
        "Path": "/",
        "RoleName": "lambda-run-role",
        "RoleId": "AROAZWKKAIG3FCDQNJCEZ",
        "Arn": "arn:aws:iam::666412007862:role/lambda-run-role",
        "CreateDate": "2026-12-04T20:24:10+00:00",
        "AssumeRolePolicyDocument": {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {
                        "Service": "lambda.amazonaws.com"
                    },
                    "Action": "sts:AssumeRole"
                }
            ]
        },
        "Description": "",
        "MaxSessionDuration": 3600,
        "MaxSigninSessionDuration": 3600,
        "Tags": [
            {
                "Key": "cloudlab",
                "Value": "c229528a5781610118925629t1w666412007862"
            }
        ],
        "RoleLastUsed": {}
    }
}

PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam list-attached-role-policies --role-name lambda-run-role
{
    "AttachedPolicies": []
}

PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam list-role-policies --role-name lambda-run-role
{
    "PolicyNames": [
        "lambda-execution-policy"
    ]
}
```

---

## 2. IAM Policy Simulations

### Simulate `EMR_EC2_DefaultRole`

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam simulate-principal-policy `
--policy-source-arn arn:aws:iam::666412007862:role/EMR_EC2_DefaultRole `
--action-names ec2:RunInstances s3:PutObject iam:CreateUser dynamodb:PutItem `
--query "EvaluationResults[*].{Action: EvalActionName, Decision: EvalDecision}" `
--output table
```

| Action | Decision |
| :--- | :--- |
| `ec2:RunInstances` | `implicitDeny` |
| `s3:PutObject` | `allowed` |
| `iam:CreateUser` | `implicitDeny` |
| `dynamodb:PutItem` | `allowed` |

### Simulate `voclabs`

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws iam simulate-principal-policy `
--policy-source-arn arn:aws:iam::666412007862:role/voclabs `
--action-names ec2:RunInstances ec2:CreateVpc iam:CreateRole iam:CreateUser s3:CreateBucket `
--query "EvaluationResults[*].{Action: EvalActionName, Decision: EvalDecision}" `
--output table
```

| Action | Decision |
| :--- | :--- |
| `ec2:RunInstances` | `allowed` |
| `ec2:CreateVpc` | `allowed` |
| `iam:CreateRole` | `implicitDeny` |
| `iam:CreateUser` | `implicitDeny` |
| `s3:CreateBucket` | `allowed` |

---

## 3. Infrastructure Validation & Deployment

### Add Infra File & Validate IAM Deliverable Template

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws cloudformation validate-template --template-body file://infra/iam-deliverable.yaml
{
    "Parameters": [
        {
            "ParameterKey": "TrustedAccountId",
            "DefaultValue": "123456789012",
            "NoEcho": false,
            "Description": "AWS Account ID permitted to assume this auditor role"
        }
    ],
    "Description": "Deliverable-only Read-Only IAM Policy and Role (cannot be deployed in AWS Academy sandbox)",
    "Capabilities": [
        "CAPABILITY_NAMED_IAM"
    ],
    "CapabilitiesReason": "The following resource(s) require capabilities: [AWS::IAM::ManagedPolicy]"
}
```

### Deploy `kv-store-network` Stack

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws cloudformation deploy `
--stack-name kv-store-network `
--template-file infra/network.yaml

Waiting for changeset to be created..
Waiting for stack create/update to complete
Successfully created/updated stack - kv-store-network
```

---

## 4. Network & Resource Verification

### Describe CloudFormation Stack Outputs

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws cloudformation describe-stacks --stack-name kv-store-network --query "Stacks[0].Outputs"
[
    {
        "OutputKey": "PrivateSubnets",
        "OutputValue": "subnet-0a330b032e72c4dac,subnet-0745a777dca7elec9",
        "ExportName": "kv-store-PrivateSubnets"
    },
    {
        "OutputKey": "VpcId",
        "OutputValue": "vpc-0a1ead5b7b008c8cb",
        "ExportName": "kv-store-VpcId"
    },
    {
        "OutputKey": "PublicSubnets",
        "OutputValue": "subnet-0a58acb9e120252ba,subnet-09e5765a73e8aa501",
        "ExportName": "kv-store-PublicSubnets"
    }
]
```

### Describe Subnets

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws ec2 describe-subnets `
--filters "Name=vpc-id,Values=vpc-0a1ead5b7b008c8cb" `
--query "Subnets[*].{Name: Tags[?Key=='Name']|[0].Value, CIDR: CidrBlock, AZ: AvailabilityZone, PublicIP: MapPublicIpOnLaunch}" `
--output table
```

| AZ | CIDR | Name | PublicIP |
| :--- | :--- | :--- | :--- |
| `us-east-1b` | `10.0.20.0/24` | `kv-store-private-b` | `False` |
| `us-east-1a` | `10.0.1.0/24` | `kv-store-public-a` | `True` |
| `us-east-1b` | `10.0.2.0/24` | `kv-store-public-b` | `True` |
| `us-east-1a` | `10.0.10.0/24` | `kv-store-private-a` | `False` |

### Describe Route Tables

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws ec2 describe-route-tables `
--filters "Name=vpc-id,Values=vpc-0a1ead5b7b008c8cb" `
--query "RouteTables[*].{Name: Tags[?Key=='Name']|[0].Value, Routes: Routes[*].{Dest: DestinationCidrBlock, Target: GatewayId}}" `
--output json
[
    {
        "Name": null,
        "Routes": [
            {
                "Dest": "10.0.0.0/16",
                "Target": "local"
            }
        ]
    },
    {
        "Name": "kv-store-public-rt",
        "Routes": [
            {
                "Dest": "10.0.0.0/16",
                "Target": "local"
            },
            {
                "Dest": "0.0.0.0/0",
                "Target": "igw-02a953a02027fd90b"
            }
        ]
    },
    {
        "Name": "kv-store-private-rt",
        "Routes": [
            {
                "Dest": "10.0.0.0/16",
                "Target": "local"
            }
        ]
    }
]
```

---

## 5. Service Quotas

### EC2 Service Quotas

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws service-quotas list-service-quotas --service-code ec2 `
--query "Quotas[?contains(QuotaName, 'Running On-Demand Standard') || contains(QuotaName, 'Elastic IP')].{Quota: QuotaName, Limit: Value}" `
--output table
```

| Limit | Quota |
| :--- | :--- |
| `256.0` | Running On-Demand Standard (A, C, D, H, I, M, R, T, Z) instances |
| `5.0` | EC2-VPC Elastic IPs |

### VPC Service Quotas

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws service-quotas list-service-quotas --service-code vpc `
--query "Quotas[?contains(QuotaName, 'VPCs per Region') || contains(QuotaName, 'NAT gateways')].{Quota: QuotaName, Limit: Value}" `
--output table
```

| Limit | Quota |
| :--- | :--- |
| `5.0` | NAT gateways per Availability Zone |
| `5.0` | Regional NAT gateways per VPC |
| `5.0` | VPCs per Region |

---

## 6. Teardown & Recreation Verification

### Teardown

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> Write-Host "Teardown duration: $($deleteTime.TotalSeconds) seconds"
Teardown duration: 32.8315093 seconds
```

### Verify VPC Cleanup (Default VPC Only)

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> aws ec2 describe-vpcs --query "Vpcs[*].{VpcId: VpcId, IsDefault: IsDefault, Cidr: CidrBlock}" --output table
```

| Cidr | IsDefault | VpcId |
| :--- | :--- | :--- |
| `172.31.0.0/16` | `True` | `vpc-085103527d0446634` |

### Recreation

```powershell
PS C:\Users\dariy\OneDrive\Документы\Programming Projects\kv-store-capstone> Write-Host "Recreation duration: $($createTime.TotalSeconds) seconds"
Recreation duration: 37.9833377 seconds
```