# Read the Excel ownership report

The email gives account, observation time, coverage and ownership totals. Open its XLSX attachment for the detail. The report describes resources actually observed during that run.

## Workbook tabs

| Tab | How to use it |
|---|---|
| Summary | Confirm account, time, regions, tag key, counts and completed checks. |
| All resources | Filter region, type and tag status. Read owner, state, creation method, related resource and Comments / next step together. Existing owners are included. |
| Coverage | Find failed, partial or unscanned checks and their reason. Incomplete checks cannot establish compliance. |
| Read me | Explain status labels and handling of incomplete creation evidence. |

The workbook freezes its header, wraps details, alternates row backgrounds and filters detail tabs. All values are text. Resource names beginning with equals signs cannot execute formulas.

## Interpret the statuses

- **Compliant** means the configured owner tag has a nonblank value. Confirm current responsibility when needed.
- **Missing** means readable tags contain no nonblank owner value.
- **Unknown** means tag access could not be established. Review the permission or supported read path.
- **Unsupported** means the object has no independent tag path in AWS or the native scanner manager. Review the parent named in its comments. These rows are excluded from missing-owner and unresolved-owner counts.
- **Partial** means coverage or attribution checks were incomplete. Inspect Coverage before drawing conclusions.

## Example to explain in a meeting

For example, a readable untagged VPC shows Missing. A denied tag read shows Unknown. A Route 53 record set shows Unsupported with a parent-hosted-zone instruction. A tagged EC2 shows Compliant in All resources.

## Creation evidence

CreateVolume is checked first for EBS. A volume created and attached close to exactly one successful instance launch may show Associated instance launch (inferred). This is a lead for review. Creation history cannot establish the current owner or whether the object was later imported into IaC. Older or unsupported events can remain unresolved.

## Verify an approved run

Match account, release digest and observation time with the approved execution. Check delivery, download the attachment and confirm it opens without repair warnings. Compare an approved resource sample with the console. Confirm totals include every resource row, unsupported items are separated and Coverage describes gaps.

Record request ID, release ID, observation time, receipt time, counts, errors and reviewers in private client records. Live tests, new resources, tag writes and retry emails require the appropriate approval. A successful manual run does not prove scheduled delivery.

The scanner remains report only. POC infrastructure owner tags are defined in Terraform and take effect when the authorized stacks are applied.
