1. **Context:** We must provision and tear down AWS infrastructure repeatedly inside an AWS Academy Learner Lab using temporary session credentials, without a persistent S3 state bucket created beforehand.

2. **Decision:** Use **AWS CloudFormation** (or Terraform with local state). CloudFormation is the preferred option because it provides AWS-managed state and native Change Sets and Drift Detection, making it particularly suitable for the control questions.

3. **Rejected Alternatives:**
   - *AWS CDK:* Adds Node.js/Python build overhead and synthesizes verbose templates that are harder to trace line by line during an oral walkthrough.
   - *Manual AWS Console clicks:* Violates reproducibility requirements and risks leaving orphaned resources that consume sandbox credits.

4. **Consequences:** Native drift detection and change sets are available out of the box, although YAML syntax is slightly more verbose than HCL.