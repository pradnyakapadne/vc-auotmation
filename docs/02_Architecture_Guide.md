# How the client scanner works

[Open the two-page architecture file](Cloud_Custodian_Architecture.drawio) in draw.io using **File > Open From > Device**. Choose a tab at the bottom. Click a service to move its icon, double-click a label to edit it and drag a connector end to reconnect it. Keep the editable file when sharing a PDF. The diagram uses the built-in AWS library and [AWS architecture symbols](https://aws.amazon.com/architecture/icons/).

## Page 1 | Scan and email

![Inventory and report delivery](Scan_and_email.png)

Start on the left. With a separately enabled schedule, EventBridge Scheduler calls Lambda at the local time in the private file. The dashed line shows this optional trigger. A separately approved manual invocation can start the same scanner. The function runs in Mumbai. It reads inventory through AWS service APIs in the approved locations. EC2 illustrates one of the groups. The outside recipient receives the consolidated message.

The solid lines below Lambda show three different jobs. CloudWatch Logs records what happened during execution. Inventory calls collect resources and tags. CloudTrail supplies available evidence when an owner is missing. Inventory can succeed even when the history lookup has no useful result.


## From AWS inventory to the inbox

1. A client-approved invocation starts the Lambda function. A schedule can invoke it later once separately enabled. A successful deployment can sit idle.
2. The function checks the account, home region and packaged settings. It uses the selected parent services in the private configuration and their definitions in [policies.yml](../policies.yml). The shipped example selects 19 groups with 106 definitions. The client approves the workload regions before scanning. Eligible global resources are counted once.
3. Cloud Custodian lists resources and checks tags. The owner key comes from the private YAML. An unreadable tag requires review; it cannot prove the owner is missing.
4. Missing ownership triggers a review of available stack markers and supported creation events. A Terraform, CloudFormation or other deployment indication points the operator to the managing code. A shared session, old resource or incomplete evidence may leave the creator unknown. The reviewed scanner writes no owner tags.
5. Lambda sends a single combined HTML and text report through SES in Mumbai. The application keeps no separate report archive. The client controls mailbox retention and access to operational logs.

## How to read one finding

Suppose a volume shows Terraform under creation method, a missing owner and an unresolved result. Find the project module, ask its managing team to confirm the owner and correct the template under the client's change process. The scanner leaves the volume alone. If an SSO email is suggested, verify who currently manages it. An SSO session can also run Terraform. Later imports into IaC may leave no creation marker.

For a partial scan look at coverage errors before counting compliance. If a region timed out or a resource lacks a tag API, missing information needs investigation. Operational state such as running or attached cannot establish whether a resource is actually used. A truncated report may omit individual rows while preserving the observed totals.


## Page 2 | Build and deployment

![Release and runtime infrastructure](Build_and_deployment.png)

Follow the two rows separately. The top row supplies software. The lower row creates and maintains the AWS resources that run it.

1. **Access.** A protected GitHub job supplies a short-lived identity token. AWS checks the exact repository and environment against an IAM role's trust policy. The image, preview and apply jobs each have their own role.
2. **Foundation.** The first operator runs Terraform locally for `infra/cicd`. The operator safeguards this local state. The installer uses the new private S3 bucket for runtime state and creates the ECR repository before the first upload.
3. **Package.** The reviewed build combines the scanner code, private YAML, catalog, dependencies and template. The publisher uploads it to ECR. The digest identifies the exact package. Lambda receives the image by digest.
4. **Runtime.** During first setup the local installer creates Lambda and its permissions, log group and disabled schedule. On subsequent releases, the infrastructure workflow manages runtime settings. The application workflow switches the image independently. This is why the diagram separates deployment from scanning.
5. **Consistency.** Before listing anything Lambda checks the account, home region and infrastructure settings plus catalog revision against its environment. A mismatch stops the scan before reporting. Use the [combined change sequence](05_GitHub_Workflows.md#plan-and-apply-infrastructure) for infrastructure settings or catalog changes. Recipient and sender edits use application publication and deployment after the one-time migration.

## Where the information lives

| Location | Information | Who needs it |
|---|---|---|
| Private ECR repository | Image containing application code and private settings | Build administrators and Lambda |
| Local foundation state and private S3 runtime state | The installation record and managed AWS objects | Trusted Terraform operators |
| CloudWatch Logs | Execution timing and troubleshooting evidence | Operations team |
| Client mailbox | Findings, resource identifiers and possible contacts | Approved recipients |

The scanner does not save reports to the Terraform bucket. The scan role reads inventory and sends through SES. The scheduler role can start the scanner. Release permissions belong to the GitHub jobs. See [the repository map](03_Repository_Guide.md) to find each definition and [the glossary](07_Glossary.md) for terms.
