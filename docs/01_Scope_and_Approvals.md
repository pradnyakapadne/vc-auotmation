# What the scanner does and who approves changes

The client wants to know which AWS resources lack an owner and who can help resolve each case. The scanner reads an agreed list of resources, checks one tag and emails the review team. A tag is a label. For example, `owner = payments-team` tells a reviewer which team to contact.

## What one scan can establish

1. **Coverage.** One installation targets one account. The private file lists approved regions and service groups. Check the [catalog table](04_Configuration_Guide.md#choose-services) for included variants. A successful scan covers only those selected checks.
2. **Ownership.** The scanner distinguishes an existing value, a readable missing value and an unreadable value. A present tag can still name a former owner. Ask the team to confirm it before acting.
3. **Creation clues.** For supported cases the scanner checks existing stack markers and creation history. Someone using an SSO session may be running a deployment tool. A possible creator is a lead for review.
4. **Action.** The scanner reports findings and sends the email. The managing team decides how to correct a resource. For example, a missing tag on a Terraform-managed volume belongs in the module that creates the volume.

Resource state is an observation at the scan time. A running server could be idle. An unattached volume could be needed for recovery. This email supplies ownership evidence. For spending decisions, get the billing and workload context separately.

## Who takes the next step?

| Decision | Responsible person | What to review |
|---|---|---|
| Account, resource scope and addresses | Client service owner | Approved regions, tag spelling, recipients and handling of sensitive data |
| Initial installation and recovery | AWS operator | Correct account, state backups, cost, access, local plans and approval text |
| Release | Repository maintainer and authorized reviewer | Main commit, exact image digest, permissions, runtime plan and previous working version |
| Missing or disputed owner | Resource manager | Management tool, accountable team and template or tagging process |
| Recurring execution | Client approver and operator | Time zone, frequency, scan duration, mail volume, cost and how to pause it |

For each AWS change or live check, record the proposed action, exact account and region, affected resources and permissions, five-day incremental cost and operational effects. Obtain approval for that action before starting. A working first email confirms one delivery. Use the [handover checklist](09_Handover.md) to confirm recurring operation separately.
