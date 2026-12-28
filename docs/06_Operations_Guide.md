# Operating an installed scanner

Start with the existing email and private release record. Obtain separate approval for new AWS checks, reruns and changes.

## After the first successful email

The scanner has already been installed. Record the approved release digest and commit, the client account and region, the time the run completed and the email receipt time. Keep the evidence in private client storage. A first-install report reflects its own timestamp and can predate a successful run.

1. Open the client's AWS console in Mumbai. Under Lambda, check the scanner status and its most recent invocation in Monitor. Open the corresponding CloudWatch log stream. Match the timestamp and report outcome with the email. Keep raw logs private.
2. Check the subject, regions and resource count. Review errors, omitted rows and unknown tags first. Compare a small authorized sample of resource IDs against the console before making claims about coverage.
3. Confirm the email reached the intended inbox, the schedule is still disabled and the owner values were preserved. A received message can still describe a partial inventory.
4. Record unresolved findings with the managing team. Route infrastructure-as-code findings to the responsible template or module. No tag updates are part of this installation.
5. A daily schedule requires a separate change window and approval. Review the proposed IAM and schedule changes, five-day estimate and duplicate-report implications first. Observe the first scheduled execution separately. A manual test does not authorize recurring scans.

## What to use next

| Situation | Next action |
|---|---|
| Read-only readiness review | Run preflight from a clean client checkout and inspect the latest private report. Existing client roles and Lambda should be recognized. |
| Application or email layout update | Review the client commit, publish through the application workflow, record the verified digest, then obtain separate deployment approval. |
| YAML, catalog or Terraform update | Compare the private settings with the approved secret. When account, region, service, schedule or catalog settings change, coordinate the image and infrastructure plan. Recipient, sender and owner-review setting edits use publish and deploy after migration. Approve the exact private plan before the image switch. Avoid scheduled runs during the transition. |
| Email missing | Check the invocation logs, Mumbai SES health, sandbox recipient eligibility, sender permissions and mailbox filters. Check for an earlier send before requesting a repeat run. |
| GitHub cannot assume a role | Compare the repository subject and exact environment name with IAM, branch restrictions and approval settings. Check token audience. |
| Error while applying | Preserve state and the release ID. Inspect the failed phase privately. Confirm any changes that succeeded before resuming. |
| Rollback request | Obtain approval and choose the verified earlier image digest with a matching configuration revision. Reconcile settings through the approved plan if needed. |

## State and recovery

The first foundation record lives under the private operator workspace. Keep an encrypted, access-controlled backup with the target marker. Runtime Terraform state is in the client state bucket at state/runtime.tfstate. Preserve bucket versions. Review locks with the operator who acquired them. Never delete a state object to fix a deployment error.

The scanner has a 900-second limit. A timeout calls for a scope and runtime review. The schedule and Lambda both have retry settings, so compare log times before treating two messages as separate scans.

## Morning review for an existing installation

1. Check the last approved configuration and handover record. If the timer is off, a quiet inbox is expected. Read the approved schedule in its local time zone.
2. Check the message date, account, selected regions and completeness before distributing a result. Use [the report guide](08_Report_and_Verification.md) to distinguish an ownership gap from a permissions problem.
3. For a partial result, record the exact failing type, region and error category. Send only the necessary details to the authorized team. A failed check can leave the total artificially low.
4. If a message was expected and is absent, follow the table below. Start with the evidence already available. Any additional live check, retry or AWS change requires separate authorization.
5. Update the private operations log with the observation time, review count, responsible person and next follow-up.

## Trace a missing or duplicate report

| Starting point | Where to look | What it tells you |
|---|---|---|
| No scheduled invocation | EventBridge Scheduler in Mumbai, group, state, expression, time zone, Lambda target and invocation role | Confirm whether a run was actually due. A disabled timer is normal at installation. |
| Scheduler tried, function did not start | Invocation permission, function status, throttling and errors in the expected time window | Resolve the start failure before considering a retry. |
| Start followed by a settings error | Lambda configuration and the last Terraform and application summaries | An infrastructure revision mismatch requires the matching Terraform and image release. A retry with identical settings will fail again. |
| Timeout or partial inventory | CloudWatch Logs, elapsed time, service type, region, denied operations and remaining lookup time | Separate access errors from time pressure. A narrower approved scan may be appropriate. |
| Sender rejected or no delivery | SES identity in Mumbai, sending status, sandbox eligibility, approved recipients and mail filters | A send accepted by SES still needs inbox confirmation. |
| Two similar messages | Compare request IDs, observation times, actual timer entries, earlier manual runs and retry history | Record whether these were two invocations or two deliveries before authorizing any further send. |

## Stop or recover a recurring run

For an unexpected delivery, first notify the client operator and restrict distribution. Identify whether it came from a manual invocation, scheduled event or retry. Closing the GitHub release window affects deployments only. If stopping the timer is necessary, obtain specific approval for the schedule change and record any emergency change for Terraform reconciliation. Pending deliveries may already be in progress.

For a bad code release, compare the previous working digest and settings with the current ones. Use the [rollback instructions](05_GitHub_Workflows.md#deploy-an-existing-image-or-roll-back). For a failed Terraform apply, preserve the saved plan version, state and the last confirmed changes. The state owner should compare actual resources with the private record before approving another plan.

[Installer troubleshooting](FIRST-DEPLOYMENT.md#troubleshooting) | [Architecture](02_Architecture_Guide.md) | [Handover](09_Handover.md)


## Partial inventory and the Excel attachment

Open Summary, then Coverage. Filter All resources for missing or unknown tags. Unsupported refers to a resource without independent tagging support or a native manager with no tag path; comments identify the parent review. It is excluded from missing-owner totals. A genuine failed tag read remains unknown.

For newly created EBS volumes, the scanner tries CreateVolume first. A tightly timed attachment to exactly one successful instance launch is shown as inferred. It cannot establish a verified volume creator and never authorizes tagging.

The Lambda layer investigation reproduced implicitDeny for lambda:ListLayerVersions. The policy includes that discovery API. The S3 global lookup reproduced PermanentRedirect in us-east-1 and succeeded in us-west-2. Only the MRAP list API uses the Oregon endpoint. Regional inventory scope is configured separately.

The attachment is generated in memory and sent through SES SendRawEmail. Messages exceeding the SES v1 10 MB encoded size limit fail explicitly; reduce the approved scope before retrying. Attachment contents include resource IDs and owner values, so restrict recipients and mailbox retention.
