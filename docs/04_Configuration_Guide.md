# Configure the ownership scanner

**Start with the installation you have.** For a new account copy [config.yaml](../config.yaml) to `config.private.yaml` in the repository root. For an existing account, get the approved private file from its custodian. Starting over with the example would replace the current scan scope and delivery addresses.

## Which file do I edit?

| Location | Who uses it | How to maintain it |
|---|---|---|
| `config.yaml` in Git | Public sample for validation and a reference for spelling | Keep the dummy account and example addresses here. |
| `config.private.yaml` on the operator workstation | The local installer and preflight | Edit this protected copy. Keep it out of commits, screenshots and tickets. |
| `CLIENT_CONFIG_YAML` in GitHub | Both manual workflows | Upload the **whole approved private file**. Save its matching source securely because the secret cannot be downloaded for editing. |
| `config.yaml` inside the ECR image | Lambda for every invocation | The build puts the secret into the image. Lambda keeps using the deployed image until a new release. Limit access to image downloads. |
| [policies.yml](../policies.yml) | Scanner and Terraform | Maps group names to resource types, scope and read permissions. Change the selection in the private YAML for groups already supported. |

Use spaces for indentation. Keep every key once. Each dash adds one list item. Lists must contain at least one unique, nonempty value and no duplicates. Use plain `true` or `false` for switches. Put quotes around account numbers and entries beginning with `@`. Save as UTF-8 without a byte-order mark, LF line endings and one final newline. The image revision includes the exact YAML bytes and catalog. The infrastructure revision includes only account and regions, selected services, schedule and catalog. Recipient, sender, owner tag key, approved owner domains and email-display changes use an application publish and deploy.

## Complete sample

This is the repository example. Replace the account, approved domains, sender and recipients privately. Review the scope before using it.

~~~yaml
# Synthetic validation sample. Use config.private.yaml outside source control.
aws:
  account_id: '123456789012'
  home_region: ap-south-1
  regions:
  - ap-south-1
  include_global: true
services:
- EC2
- EIP
- EBS
- DynamoDB
- CloudWatch
- Lambda
- VPC
- WAF
- SecretsManager
- Route53
- ELB
- EventBridge
- S3
- RDS
- ECR
- APIGateway
- EKS
- ECS
- CloudFront
ownership:
  tag_key: owner
  auto_tag: false
  allowed_email_domains:
  - '@example.invalid'
schedule:
  enabled: false
  expression: cron(30 17 * * ? *)
  timezone: Asia/Kolkata
report:
  sender: scanner@example.invalid
  recipients:
  - review@example.invalid
  include_running_resources: true
~~~

## Account and location

| Key | What to enter | Example or consequence |
|---|---|---|
| `aws.account_id` | The client's 12-digit AWS account ID in quotes. Match the approved sign-in and GitHub secret. | The sample ID and all-zero value are rejected for installation. A different account requires its own installation and review. |
| `aws.home_region` | Keep `ap-south-1`, Mumbai. This hosts Lambda, ECR, Scheduler and the SES sender. | The installer checks Mumbai. Changing a region name here cannot move a deployment. |
| `aws.regions` | List approved inventory regions, one per line. Start with `ap-south-1`. | The same scanner queries each listed region. Adding regions expands work and can cause timeouts. Review access and scope before expansion. |
| `aws.include_global` | Set `true` if eligible global resources are approved, otherwise `false`. | Global checks run once through the global service path using us-east-1. This does not add a regional workload scan there. |

## Choose services

`services` is a list of exact, case-sensitive names. Use the following table to see what each group includes. For example, choosing EC2 alone leaves out the separate EBS and EIP groups. Each entry expands into the resource types shown, subject to scope. The selected groups also influence what Terraform permits the scanner to read.

| Group | Types | Cloud Custodian names |
|---|---:|---|
| EC2 | 9 | `aws.ami`, `aws.ec2`, `aws.ec2-capacity-reservation`, `aws.ec2-host`, `aws.ec2-instance-ami`, `aws.ec2-reserved`, `aws.ec2-spot-fleet-request`, `aws.key-pair`, `aws.launch-template-version` |
| EIP | 1 | `aws.elastic-ip` |
| EBS | 2 | `aws.ebs`, `aws.ebs-snapshot` |
| DynamoDB | 3 | `aws.dynamodb-backup`, `aws.dynamodb-stream`, `aws.dynamodb-table` |
| CloudWatch | 8 | `aws.alarm`, `aws.cloudwatch-dashboard`, `aws.composite-alarm`, `aws.delivery-destination`, `aws.destination`, `aws.insight-rule`, `aws.log-group`, `aws.log-metric` |
| Lambda | 3 | `aws.lambda`, `aws.lambda-event-source-mapping`, `aws.lambda-layer` |
| VPC | 21 | `aws.client-vpn-endpoint`, `aws.customer-gateway`, `aws.eni`, `aws.flow-log`, `aws.internet-gateway`, `aws.mirror-session`, `aws.mirror-target`, `aws.nat-gateway`, `aws.network-acl`, `aws.peering-connection`, `aws.prefix-list`, `aws.route-table`, `aws.security-group`, `aws.subnet`, `aws.transit-attachment`, `aws.transit-gateway`, `aws.vpc`, `aws.vpc-endpoint`, `aws.vpc-endpoint-service-configuration`, `aws.vpn-connection`, `aws.vpn-gateway` |
| WAF | 3 | `aws.waf`, `aws.waf-regional`, `aws.wafv2` |
| SecretsManager | 1 | `aws.secrets-manager` |
| Route53 | 6 | `aws.healthcheck`, `aws.hostedzone`, `aws.r53domain`, `aws.resolver-logs`, `aws.resolver-rule`, `aws.rrset` |
| ELB | 3 | `aws.app-elb`, `aws.app-elb-target-group`, `aws.elb` |
| EventBridge | 5 | `aws.event-api-destination`, `aws.event-bus`, `aws.event-connection`, `aws.event-rule`, `aws.event-rule-target` |
| S3 | 5 | `aws.s3`, `aws.s3-access-point`, `aws.s3-access-point-multi`, `aws.s3-directory`, `aws.s3-storage-lens` |
| RDS | 12 | `aws.rds`, `aws.rds-cluster`, `aws.rds-cluster-param-group`, `aws.rds-cluster-snapshot`, `aws.rds-db-shard-group`, `aws.rds-global-cluster`, `aws.rds-param-group`, `aws.rds-proxy`, `aws.rds-reserved`, `aws.rds-snapshot`, `aws.rds-subnet-group`, `aws.rds-subscription` |
| ECR | 2 | `aws.ecr`, `aws.ecr-image` |
| APIGateway | 10 | `aws.apigw-domain-name`, `aws.apigwv2`, `aws.apigwv2-route`, `aws.apigwv2-stage`, `aws.rest-account`, `aws.rest-api`, `aws.rest-client-certificate`, `aws.rest-resource`, `aws.rest-stage`, `aws.rest-vpclink` |
| EKS | 2 | `aws.eks`, `aws.eks-nodegroup` |
| ECS | 5 | `aws.ecs`, `aws.ecs-container-instance`, `aws.ecs-service`, `aws.ecs-task`, `aws.ecs-task-definition` |
| CloudFront | 5 | `aws.cloudfront-function`, `aws.cloudfront-key-value-store`, `aws.distribution`, `aws.origin-access-control`, `aws.streaming-distribution` |

For example, to focus a review on compute, disks and public addresses, replace the existing service list with this block. Keep all other sections in the same file.

~~~yaml
services:
  - EC2
  - EBS
  - EIP
~~~

Some resource types lack readable tags or reliable creation history. They may appear as unverified or unresolved. A new parent group needs a corresponding catalog definition and review of its permissions. Check the [catalog](../policies.yml) before proposing a new name.

The table marks global types explicitly. A type marked **both** can have regional and global entries. Unmarked types use the approved regions. If you turn off global discovery and choose only global resource types, the scanner has no targets and validation stops.

## Ownership rules

| Key | What to enter | How to interpret the result |
|---|---|---|
| `ownership.tag_key` | Use the exact tag spelling expected by the client, such as `owner` or `Owner`. | Capitalization matters. A readable nonblank value counts as present. A missing key or blank value needs review. A tag that cannot be read is unverified. |
| `ownership.auto_tag` | Keep `false`. | This release rejects `true`. The scanner can suggest who to contact and leaves all resource tags alone. |
| `ownership.allowed_email_domains` | List exact approved lower-case domains, for example `'@example.com'`. Include the leading @. | Each subdomain needs its own entry. Wildcards and full mailbox names are invalid here. This list filters possible creator emails and has no effect on report delivery. |

A person can sign in with company SSO and then use Terraform. An approved email in that session is evidence of who ran a command. It cannot establish the current owner. Review creation events and management markers. For a managed resource, ask the team to update its template. For missing or conflicting evidence, keep the finding unresolved. The [architecture guide](02_Architecture_Guide.md) explains this decision.

## Daily schedule

| Key | What to enter | Example |
|---|---|---|
| `schedule.enabled` | Keep `false` for installation. Changing to `true` later requires separate authorization for recurring scans, delivery and cost. | A disabled schedule still exists. A manual scan requires separate approval. |
| `schedule.expression` | One daily expression in the form `cron(minute hour * * ? *)` using 24-hour time. | `cron(30 17 * * ? *)` means 5:30 PM every day, including weekends. For 9:05 AM use `cron(5 9 * * ? *)`. |
| `schedule.timezone` | A valid time zone name such as `Asia/Kolkata`. | The hour above uses that local clock. For India keep this value and enter the desired Indian time directly. |

The timer is separate from the GitHub release switch. A schedule edit changes the packaged revision too. Plan a quiet window for the [combined release](05_GitHub_Workflows.md#plan-and-apply-infrastructure).

## Email settings

| Key | What to enter | Example |
|---|---|---|
| `report.sender` | One plain email address authorized to send through SES in Mumbai. Check identity verification and role permissions. | `scanner@example.com` is a format example. Replace it with the client's verified sender. |
| `report.recipients` | One to 50 unique approved addresses in a list. Check recipient eligibility during SES sandbox operation. | Use a restricted review mailbox. All listed addresses receive the same account and resource information in one To list. |
| `report.include_running_resources` | Use `true` for a summary of observed resource states. Set `false` to omit the detailed status breakdown. | This setting controls presentation. Stopped resources still count toward ownership checks. |

## GitHub settings that sit outside the YAML

Under **Settings > Secrets and variables > Actions**, select **Secrets** for the first three entries and **Variables** for the last one. An administrator maintains them in the client repository.

| Name | Value and timing |
|---|---|
| `AWS_ACCOUNT_ID` | Same twelve digits as `aws.account_id`, without YAML quotes. Required before connected preflight. |
| `CLIENT_CONFIG_YAML` | File contents including all sections. Required before connected preflight. |
| `BOOTSTRAP_IMAGE_URI` | After first publication, set the full immutable address `<account>.dkr.ecr.ap-south-1.amazonaws.com/custodian-poc/scanner@sha256:<64 lowercase hex digits>`. Terraform uses this input. The release summary records the active digest separately. |
| `AWS_RELEASE_ENABLED` | Repository variable. Use `false` outside an approved manual release window. Use `true` only for the authorized steps. |

## What should stay outside the client file?

Keep the repository name, environment names, role trust, Docker dependencies, Terraform state location and IAM policy definitions in the reviewed deployment files. AWS sign-in uses the operator profile or a temporary job role. A password, access key, GitHub token or private key never belongs in the image. A new YAML key needs a supported code change before it can be used.

## One-time migration to application-only email updates

Publish an image from the new main commit, then review and apply the Terraform changes before deploying that digest. The plan grants SendEmail for the account's Mumbai identity wildcard and replaces SCAN_REVISION with INFRA_REVISION. Expected changes are the scanner role policy and Lambda environment. Review any additional changes before approval. Keep scans paused during this transition. The previous image expects the old environment key, so invocation can fail until the new image deploys. A rollback to an image from before this migration requires a matching infrastructure rollback.

After migration, a recipient or sender edit requires an updated CLIENT_CONFIG_YAML, image publication and deployment. The role permits any SES identity in the home region and account. SES still requires verified senders and, while in the sandbox, eligible verified recipients. An image can therefore deliver to a newly configured address without a matching IAM list.

## Change a recipient safely

1. Obtain the current approved private file. Confirm the account and the mailbox's permission to receive resource details. Back up the prior version privately.
2. Edit just the recipient list. Leave the sender and other settings intact. Check that Git ignores the file with `git check-ignore config.private.yaml`. Stop if it prints nothing.
3. From the repository root, with the [workstation prerequisites](FIRST-DEPLOYMENT.md) installed, check the local file. This command also writes a local report. Use a separate report name to preserve earlier evidence.

~~~powershell
python bootstrap.py preflight --offline --config .\config.private.yaml --report report-offline.md
~~~

Open `report-offline.md`. An offline hold is expected. Bootstrap requires the timer and automatic tagging to be disabled, including during offline preflight. For an already enabled timer, review the intended settings in the release process and preserve the real file. Offline mode stops before cloud checks. It cannot verify mail delivery, account access or the hidden secret. Keep the report private. Fix duplicate keys, wrong indentation, invalid values and missing sections before continuing.

4. After change authorization, confirm the destination and use the private file as input. In PowerShell, the second line passes the file to GitHub without displaying the YAML. This replaces the repository secret.

~~~powershell
gh repo view --json nameWithOwner,visibility
cmd.exe /d /c "gh secret set CLIENT_CONFIG_YAML < config.private.yaml"
~~~

5. After the one-time migration below, follow [the release steps](05_GitHub_Workflows.md). Publish and deploy the matching digest. Terraform is needed when account or regions, selected services, schedule, catalog or infrastructure definitions change. The updated recipient takes effect on the next approved scan after successful release. Verify receipt in the new mailbox and record it privately.

Compare validation rules in [the Lambda loader](../src/handler.py), ownership checks in [ownership.py](../src/ownership.py) and output in [report.py](../src/report.py).
