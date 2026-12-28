# How the client scanner works

## From AWS inventory to the inbox

1. A client-approved invocation starts the Lambda function. A schedule can invoke it later once separately enabled. A successful deployment can sit idle.
2. The function checks the account, home region and packaged settings. It uses the selected parent services in the private configuration and their definitions in [policies.yml](../policies.yml). The shipped example selects 19 groups with 106 definitions. The client approves the workload regions before scanning. Eligible global resources are counted once.
3. Cloud Custodian lists resources and checks tags. The owner key comes from the private YAML. An unreadable tag requires review; it cannot prove the owner is missing.
4. Missing ownership triggers a review of available stack markers and supported creation events. A Terraform, CloudFormation or other deployment indication points the operator to the managing code. A shared session, old resource or incomplete evidence may leave the creator unknown. The reviewed scanner writes no owner tags.
5. Lambda sends a single combined HTML and text report through SES in Mumbai. The application keeps no separate report archive. The client controls mailbox retention and access to operational logs.

## How to read one finding

Suppose a volume shows Terraform under creation method, a missing owner and an unresolved result. Find the project module, ask its managing team to confirm the owner and correct the template under the client's change process. The scanner leaves the volume alone. If an SSO email is suggested, verify who currently manages it. An SSO session can also run Terraform. Later imports into IaC may leave no creation marker.

For a partial scan look at coverage errors before counting compliance. If a region timed out or a resource lacks a tag API, missing information needs investigation. Operational state such as running or attached cannot establish whether a resource is actually used. A truncated report may omit individual rows while preserving the observed totals.

## Common terms

| Term | Plain meaning |
|---|---|
| IAM role | A named set of AWS permissions that an approved caller can use temporarily. |
| OIDC | The sign-in method GitHub uses to prove which release job is requesting AWS access. |
| Trust subject | The exact repository and environment the IAM role accepts. |
| Terraform state | Terraform's private link between each resource definition and its actual AWS object. |
| Plan / apply | Preview a specific proposed change, then make the approved change. |
| ECR / digest | AWS stores the scanner's container image in ECR. The digest identifies the exact image contents. |
| IaC | Infrastructure as code. For example, a Terraform module or CloudFormation stack. |
| CloudTrail | AWS event history used to look for who created a resource and which tool they used. |
| SES | The service that delivers the report to approved addresses. |

For component names, open the [repository map](../README.md). For the original design, consult the [historical architecture](poc/02_Architecture_Guide.md).
