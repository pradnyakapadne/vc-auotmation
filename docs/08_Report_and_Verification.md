# Read the email and verify a run

Use an existing approved email first. A release job, a successful Lambda invocation and a message in the inbox answer three different questions. Start with the message the user actually received.

## Read from top to bottom

1. **Subject.** Check the account, date and review count. Compare the observation time and regions with the expected window. A forwarded email might refer to an older run.
2. **Coverage.** Complete means the inventory checks finished for the selected scope. Partial means some information is incomplete. Check errors, unreadable tags and creation-lookup failures. A zero count on a partial report cannot prove there are no resources.
3. **Ownership totals.** Resources seen consist of those with a value, missing a value or unverified. Review combines missing and unverified. The report-only scanner leaves those values as it found them.
4. **Findings.** Read the resource type, ID and region together. Use the creation method and reason as evidence. Check a suggested contact before assigning ownership.
5. **Coverage errors and operational status.** Route failed reads to the operator. Resource state describes what the service returned at scan time. If lines were omitted for size, use the totals and request an approved narrower review if necessary.

## Example to explain in a meeting

Suppose the scanner observes 20 resources. Sixteen have an owner, three have a missing value and one has tags it cannot read. **Four items need review.** The report is partial because one check is uncertain. The three missing tags and the unreadable tag need different follow-up.

| Example finding | What to do |
|---|---|
| Volume, missing, Terraform | Ask the module maintainer to review its tag inputs. A later deployment could overwrite a console edit. |
| Instance, missing, likely console SSO | Ask the suggested creator who currently manages the instance. Confirm management method with the team. |
| Bucket, unverified | Ask whether the scanner could read the tag set and confirm bucket location. Avoid assuming it is unowned. |
| Unknown creator | Check older deployment records and the service team. Preserve uncertainty if evidence is incomplete. |

## Collect evidence for an approved run

Use the client's existing evidence first. For any new AWS verification or invocation, agree on scope, permission, five-day cost and delivery impact before proceeding.

| Check | Evidence of success | If it differs |
|---|---|---|
| Release | Approved commit, expected Lambda image digest, matching revision and account | Reconcile the [release record](05_GitHub_Workflows.md) before starting a scan. |
| Invocation | Mumbai Lambda log stream for the correct time, request ID and report status | Look for startup or timeout errors. A failed invocation can still have attempted delivery. |
| Delivery | Intended mailbox received the expected subject, timestamp, readable table and reading instructions | Check SES and mailbox filtering before another send. |
| Inventory | A small approved sample agrees with the resource IDs, tag spelling and scope observed at that time | Document gaps by type and region. Account for resources that changed after the scan. |
| No writes | Reviewed report-only settings, role permissions and unchanged tags on the authorized sample | Escalate unexpected writes for investigation. |
| Recurrence | Actual timer state, local time and next planned observation agree with the approval | A first manual run provides no evidence of scheduled delivery. |

## Record the outcome privately

Record the release ID, observation time with time zone, request ID, email receipt time, complete checks versus expected checks, observed totals, remaining gaps and the person responsible for each. Mark checks without evidence as **pending**. Keep resource IDs, emails and screenshots in the client's restricted records. Use [operations](06_Operations_Guide.md) to investigate problems.
