# Milestone 1 — IaC Recreatability Benchmark

**Stack Name:** `kv-store-network`  
**Template:** `infra/network.yaml`  
**Region:** `us-east-1`

---

## 1. Test Procedure & Exact Timings

Using PowerShell `Measure-Command`, the live VPC stack was completely torn down, verified absent, and recreated solely from `infra/network.yaml`.

### Step A: Full Stack Teardown
```powershell
$deleteTime = Measure-Command {
    aws cloudformation delete-stack --stack-name kv-store-network
    aws cloudformation wait stack-delete-complete --stack-name kv-store-network
}
Write-Host "Teardown duration: $($deleteTime.TotalSeconds) seconds"
```
* **Measured Teardown Time:** **`32.83 seconds`** (`32.8315093s`)

### Step B: Clean-State Verification
```powershell
aws ec2 describe-vpcs --query "Vpcs[*].{VpcId:VpcId,IsDefault:IsDefault,Cidr:CidrBlock}" --output table
```
* **Result:** Only the AWS default VPC (`vpc-085103527d0446634`, `172.31.0.0/16`) remained; zero orphaned subnets, route tables, or Internet Gateways existed.

### Step C: Full Stack Recreation from IaC Alone
```powershell
$createTime = Measure-Command {
    aws cloudformation deploy --stack-name kv-store-network --template-file infra/network.yaml
}
Write-Host "Recreation duration: $($createTime.TotalSeconds) seconds"
```
* **Measured Recreation Time:** **`37.98 seconds`** (`37.9833377s`)

---

## 2. Dependency Management & Failure Analysis

* **First-Attempt Behavior:** Both teardown and recreation succeeded cleanly on the first automated run with zero manual intervention.
* **Prevented Race Condition (`DependsOn`):** In CloudFormation, `AWS::EC2::Route` (`PublicDefaultRoute`) references `InternetGateway`, which must already be attached to `VPC` via `AWS::EC2::VPCGatewayAttachment`. Without an explicit `DependsOn: VPCGatewayAttachment` attribute, CloudFormation can attempt to create the `0.0.0.0/0` route concurrently with the gateway attachment and fail with `Route table ... cannot be associated with an unattached InternetGateway`. Including `DependsOn: VPCGatewayAttachment` eliminated this failure mode during both creation and reverse-order deletion.