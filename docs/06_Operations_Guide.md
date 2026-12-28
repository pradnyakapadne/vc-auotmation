# Operating an installed scanner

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
| YAML, catalog or Terraform update | Compare the private settings with the approved secret. If the revision changes, coordinate a matching image and infrastructure plan. Approve the exact private plan before the image switch. Avoid scheduled runs during the transition. |
| Email missing | Check the invocation logs, Mumbai SES health, sandbox recipient eligibility, sender permissions and mailbox filters. Check for an earlier send before requesting a repeat run. |
| GitHub cannot assume a role | Compare the repository subject and exact environment name with IAM, branch restrictions and approval settings. Check token audience. |
| Error while applying | Preserve state and the release ID. Inspect the failed phase privately. Confirm any changes that succeeded before resuming. |
| Rollback request | Obtain approval and choose the verified earlier image digest with a matching configuration revision. Reconcile settings through the approved plan if needed. |

## State and recovery

The first foundation record lives under the private operator workspace. Keep an encrypted, access-controlled backup with the target marker. Runtime Terraform state is in the client state bucket at state/runtime.tfstate. Preserve bucket versions. Review locks with the operator who acquired them. Never delete a state object to fix a deployment error.

The scanner has a 900-second limit. A timeout calls for a scope and runtime review. The schedule and Lambda both have retry settings, so compare log times before treating two messages as separate scans.

[First deployment and troubleshooting](../FIRST-DEPLOYMENT.md#troubleshooting) · [Email and scanner architecture](02_Architecture_Guide.md) · [Historical POC operations](poc/06_Operations_Guide.md)
