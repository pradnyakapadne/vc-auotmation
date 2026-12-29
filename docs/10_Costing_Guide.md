# Costing guide for the AWS ownership scanner

Reviewed on 29 December 2026. All amounts are USD before tax, credits and discounts. A planning month is 30 days and a year is 365 days.

## What should we budget?

The worked example estimates **USD 0.008 per day, USD 0.23 per 30 days and USD 2.83 per year**. It assumes one three-minute scan daily, 1 GiB of retained container data, three recipients and the log, attachment and request allowances below. Round the planning budget to **USD 0.25 per 30 days** under these assumptions.

These are usage estimates. The exact accumulated bill for all testing is **unverified**. The AWS CLI available during this review continued to report an expired SSO token, including after the operator confirmed renewal. Its local cache showed a 28 December expiry. Consequently, current storage bytes, billed execution durations, invocation totals and account discounts could not be retrieved.

The estimate uses the repository configuration, earlier verified deployment details, the successful three-minute test reported in the conversation and current public regional rates. Replace the stated assumptions with measured numbers when access is restored.

## Evidence available

| Item | Available evidence | Confidence and implication |
|---|---|---|
| Scanner function | One x86 Lambda, 1,024 MB, 900-second timeout | Terraform and earlier live verification establish the compute configuration. A timeout is the maximum, not the duration billed for every run. |
| Successful test | Approximately three minutes, email delivered, 403 resources observed and 184 of 201 checks completed | User-provided execution evidence supplies the representative runtime. Exact billed milliseconds remain unavailable. |
| Local private configuration | 19 service groups, two workload regions and three recipients | Counts were read without copying private addresses into this document. |
| Scheduling | Local schedule.enabled is false | One daily run is a future operating scenario. Actual live timer state needs a fresh read. |
| ECR | Several release images existed in the earlier investigation | The repository exists. Its current unique compressed bytes were not measured. |
| Logs | One scanner log group with 14-day retention in Terraform | Actual ingestion and retained bytes remain unmeasured. |
| State | One versioned S3 bucket, runtime state and saved release plans | Current and noncurrent versions consume storage. Plan versions expire after seven days. |
| Excel release | XLSX generated in memory and attached through SES SendRawEmail | No application report bucket or database is created. Production attachment size is not yet measured. |
| Prices | AWS public Mumbai offer files and official service pages | Regional compute/storage prices verified during this review. |
| Actual billing | No fresh billing allocation or complete usage export | No claim is made about the final invoice or remaining credits. |

Existing EC2 instances, EBS volumes and other client workloads are scanned resources. Their normal workload charges are separate. If an EC2/EBS fixture was created specifically for testing, add its cost using its type, size and exact creation/deletion times. The scanner email alone cannot establish those charges.

## Which components can cost money?

| Component | Quantity / configuration | Charge driver | Behavior |
|---|---|---|---|
| Lambda | One 1 GB x86 function in Mumbai | Billed execution seconds and requests | An idle on-demand function consumes no scan compute. Failures and retries can still be billed. |
| ECR | One private repository and retained releases | Stored compressed image layers | Continues between runs. Shared layers should be counted once. |
| CloudWatch Logs | One log group, 14-day retention | Ingested and retained bytes | Error-heavy tests may generate additional logs. |
| Scheduler | One schedule and schedule group | Invocations | A disabled schedule has no scheduled invocation usage. |
| S3 | One private versioned deployment bucket | Current/noncurrent bytes and API requests | State versions accumulate. Plans expire after seven days. |
| SES | Existing sender identity, three configured recipients | Recipient deliveries and attachment data | One report to three people counts as three outbound recipient deliveries. |
| IAM / OIDC | Two runtime roles, three release roles, policies and federation | No additional charge for these IAM objects | Permissions do not create recurring compute. |
| CloudTrail lookup | Existing management-event history | Event History viewing has no charge | This implementation creates no paid event store or new trail. |
| Inventory reads | List/describe/tag calls to selected services | Service-specific API charges where applicable | Budget S3 requests. Many control-plane list/describe calls have no separate charge. |
| GitHub Actions | Standard Ubuntu runners in the public repository verified during this review | Standard public-runner compute is free | Private repositories, artifacts, caches and larger runners have separate rules. |
| Encryption | S3 AES256 and ECR AES256 | No dedicated customer-managed key provisioned here | No monthly customer-managed KMS key appears in the Terraform. |
| Workbook | Generated in memory | Included in Lambda runtime and SES attachment bytes | No separate report-storage infrastructure. |

Bucket policies, log retention settings, IAM inline policies and access controls are Terraform objects, not separate hourly servers. The source provisions no NAT gateway, dedicated EC2 host, Step Functions workflow or DynamoDB locking table. Lambda has no provisioned concurrency and uses the included 512 MB temporary-storage default.

## Rates used

| Service charge | Rate | Regional usage reference |
|---|---:|---|
| Lambda x86 compute, first paid tier | USD 0.0000166667 per GB-second | APS3-Lambda-GB-Second |
| Lambda requests | USD 0.20 per million | APS3-Request |
| ECR private standard storage | USD 0.10 per GB-month | APS3-TimedStorage-ByteHrs |
| S3 Standard, first storage tier | USD 0.025 per GB-month | APS3-TimedStorage-ByteHrs |
| S3 PUT/COPY/POST/LIST | USD 0.005 per 1,000 requests | APS3-Requests-Tier1 |
| S3 GET and other requests | USD 0.0004 per 1,000 requests | APS3-Requests-Tier2 |
| Standard CloudWatch log ingestion | USD 0.67 per GB | APS3-DataProcessing-Bytes |
| CloudWatch log storage | USD 0.03 per GB-month | APS3-TimedStorage-ByteHrs |
| SES outbound, assumed a la carte plan | USD 0.10 per 1,000 recipient deliveries | Check the account's SES plan |
| SES attachment data | USD 0.12 per GB | Budget all recipient copies |
| Scheduler before its included allowance | USD 1 per million invocations | Published monthly allowance is 14 million |

The regional rates were read from [Lambda](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSLambda/current/ap-south-1/index.json), [ECR](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonECR/current/ap-south-1/index.json), [S3](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonS3/current/ap-south-1/index.json) and [CloudWatch](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonCloudWatch/current/ap-south-1/index.json) public price files. These URLs change as AWS updates prices.

SES also offers bundled plans. The example uses its published a la carte rate. Essentials, for example, is listed at USD 0.16 per 1,000 at its first tier. Account-specific enrollment was not verified. [SES pricing](https://aws.amazon.com/ses/pricing/)

The tiny gross Scheduler charge is included below without assuming an available allowance. [Scheduler pricing](https://aws.amazon.com/eventbridge/pricing/)

## Inputs for the worked example

| Input | Value | Basis |
|---|---:|---|
| Lambda memory | 1,024 MB / 1 GB | Last verified configuration |
| Time per run | 180 seconds | Approximate successful test |
| Runs per day | One | Forecast; local timer configuration is disabled |
| Recipients | Three | Local configuration count |
| Attachment budget | 1 MiB per recipient per run | Allowance, not observed production size |
| ECR storage | 1 GiB | Replace with measured unique compressed bytes |
| S3 current plus older versions | 5 MiB | Replace with measured retained bytes |
| Log ingestion | 1 MiB per run | Allowance, not observed log volume |
| Retained log window | 14 days | Terraform retention; compression ignored conservatively |
| S3 requests | 10 PUT/LIST plus 100 GET/other per day | Small combined operational/release allowance |
| Discounts / credits | None applied | Gross planning prices |

A MiB is 1,048,576 bytes and a GiB is 1,073,741,824 bytes. The storage and attachment arithmetic uses these byte conversions as a transparent planning convention. AWS metering and invoice units determine final charges. Lambda compute uses memory MB / 1,024.

## Daily and long-term estimate

Amounts below are estimates from the inputs above, before allowances or credits. Six decimal places make small costs visible. Totals use unrounded numbers.

| Component | 1 day | 5 days | 30 days | 365 days |
|---|---:|---:|---:|---:|
| Lambda compute | USD 0.003000 | USD 0.015000 | USD 0.090000 | USD 1.095002 |
| Lambda requests | USD 0.000000 | USD 0.000001 | USD 0.000006 | USD 0.000073 |
| SES recipients | USD 0.000300 | USD 0.001500 | USD 0.009000 | USD 0.109500 |
| SES attachment allowance | USD 0.000352 | USD 0.001758 | USD 0.010547 | USD 0.128320 |
| ECR storage | USD 0.003333 | USD 0.016667 | USD 0.100000 | USD 1.216667 |
| S3 state storage | USD 0.000004 | USD 0.000020 | USD 0.000122 | USD 0.001485 |
| S3 request allowance | USD 0.000090 | USD 0.000450 | USD 0.002700 | USD 0.032850 |
| CloudWatch ingestion allowance | USD 0.000654 | USD 0.003271 | USD 0.019629 | USD 0.238818 |
| CloudWatch retained logs | USD 0.000014 | USD 0.000068 | USD 0.000410 | USD 0.004990 |
| Scheduler before allowance | USD 0.000001 | USD 0.000005 | USD 0.000030 | USD 0.000365 |
| **Total** | **USD 0.007748** | **USD 0.038741** | **USD 0.232444** | **USD 2.828071** |

The retained-log calculation assumes the 14-day window is full. Initial storage is smaller. A 365-day projection differs slightly from twelve 30-day months.

## Cost of the test we have evidence for

| Item | Calculation | Estimate |
|---|---|---:|
| Approximately three-minute scan | 180 x 1 GB x USD 0.0000166667 | USD 0.003000 |
| One invocation | 1 x USD 0.0000002 | USD 0.0000002 |
| Successful report to three recipients | 3 x USD 0.0001 | USD 0.000300 |
| Attachment allowance for the Excel release | 3 x 1 MiB / 1 GiB x USD 0.12 | USD 0.000352 |
| Compute, request and delivery subtotal | Sum above | USD 0.003652 |

Add storage, logs and inventory requests from the main table. The attachment row is a budget for the new Excel release, not proof that an earlier HTML-only email incurred attachment charges.

The conversation contains several earlier tests and failed attempts. The total invocation count, billed durations, historical storage and delivery bytes were not available during this review. Their accumulated cost is unverified. Do not describe the three-minute subtotal as the whole testing bill.

A failed invocation can incur runtime charges. A rejected send does not establish a successful email delivery. One full 900-second invocation at 1 GB would consume approximately USD 0.015 in compute before discounts. Additional retry invocations add cost.

## Idle cost

With a disabled timer and no manual runs, scan compute and outgoing report usage stop. Images and state versions still occupy storage; existing logs remain until retention removes them.

At the example 1 GiB ECR and 5 MiB S3 size, steady idle storage after logs expire is approximately **USD 0.100122 per 30 days**, or **USD 0.003337 per day**. Actual bytes need measuring. Closing the GitHub release gate does not stop a separately enabled timer or delete retained images.

## Effect of runtime and frequency

Other per-run assumptions stay fixed below, including recipients, log bytes, attachment budget and request allowance. Retained-log volume scales with run frequency.

| Runtime per scan | Scans per day | Estimated 30-day cost |
|---|---:|---:|
| 60 seconds | 1 | USD 0.1724 |
| 180 seconds | 1 | USD 0.2324 |
| 900 seconds | 1 | USD 0.5924 |
| 180 seconds | 4 | USD 0.6294 |
| 180 seconds | 24 | USD 3.2759 |

A wider scan may increase logs, API requests and attachment size too. Its effect can exceed runtime alone.

| Unique image data retained | ECR cost per day | ECR cost per 30 days |
|---|---:|---:|
| 0.5 GiB | USD 0.001667 | USD 0.05 |
| 1 GiB | USD 0.003333 | USD 0.10 |
| 5 GiB | USD 0.016667 | USD 0.50 |
| 10 GiB | USD 0.033333 | USD 1.00 |

Every extra 1 GiB of unique retained image data adds about USD 0.10 per month. Summing each image's displayed size can double-count shared layers.

The repository's lifecycle expires untagged images after 14 days. Tagged releases may remain indefinitely. Older Terraform state versions also persist. Storage can therefore grow over time despite a constant daily schedule.

## Allowances and the final amount paid

| Adjustment | Interpretation |
|---|---|
| Lambda | AWS publishes one million requests and 400,000 GB-seconds monthly. The daily example consumes 5,400 GB-seconds per 30 days. Other functions can use the same account allowance. |
| Scheduler | AWS publishes 14 million monthly invocations. Verify eligibility and shared usage. |
| ECR | Eligible new customers may receive a private-repository storage allowance. Verify account age and terms. |
| CloudWatch | Check applicable allowances and usage by other workloads. |
| Credits | Eligible charges may be offset until credits are exhausted or expire. Remaining balance was not verified. |
| Currency and taxes | Apply the account's actual currency conversion and applicable taxes to the invoice. |

The guide uses gross rates so the example can be reused after allowances are consumed. A zero payable invoice does not mean zero metered usage. [Lambda pricing](https://aws.amazon.com/lambda/pricing/) · [ECR pricing](https://aws.amazon.com/ecr/pricing/)

## Deployment and investigation costs

| Activity | Possible cost | Reference example |
|---|---|---|
| Publish an image | Newly retained ECR layers and any applicable external transfer | 100 MiB of new unique data adds roughly USD 0.00977 per full month retained. |
| Terraform plan/apply | S3 reads, writes, saved plans and state-lock objects | 20 PUT/LIST and 100 GET requests cost approximately USD 0.00014. |
| Public GitHub standard Ubuntu jobs | Standard public-runner compute is free | Private repositories, caches, artifacts and other runner types follow separate rules. |
| Read logs or metrics | Monitoring API/query charges where applicable | Actual investigation request volume was not metered. |
| CloudTrail Event History | Viewing history is free | The scanner uses existing history. |
| Read S3 tags | Requests where billed | Include them in the request budget. |
| Apply owner tags or IAM changes | No new hourly compute resource | Existing resource usage continues. |
| Retry Lambda | Runtime, logs, requests and successful email delivery | Count each invocation separately. |

Confirm current GitHub visibility and runner/storage settings before allocating external CI costs. [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

CloudTrail Event History is separate from paid trail/event-store configurations. [CloudTrail Event History](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html)

## Replace assumptions with measured costs

1. Verify the client account and Mumbai profile. Keep raw state, billing records and logs in private client storage.
2. Read REPORT-line Billed Duration for every invocation in the window. Sum billed milliseconds / 1,000 x memory MB / 1,024. Reconcile invocation counts and errors with CloudWatch, including retries.
3. Measure representative outgoing message and attachment bytes. Count successful recipient deliveries and verify the SES pricing plan. API acceptance and inbox receipt are separate evidence.
4. Sum unique compressed ECR layers. Review storage over the dated period because a current snapshot does not establish historical GB-months.
5. Measure current and noncurrent S3 object versions. Check plan expiration and state-version growth. Resource counts alone do not provide stored bytes.
6. Read CloudWatch IncomingBytes and retained storage for the scanner log group. Confirm retention.
7. Read the actual Scheduler state and schedule. The local disabled setting is desired configuration, not proof of current live state.
8. Compare with the same dated AWS Billing or Cost Explorer window, allowing for billing delay. Service totals can include unrelated workloads. Cost-allocation tags may need activation and may not backfill earlier usage.
9. Record measured inputs, observation time, scope, rates and billed results privately. Refresh this example when runtime, scan frequency, image retention or service prices change.

## Review scope

No invocation, email, deployment, resource creation or cleanup was performed for this guide. Public prices and source definitions were checked; fresh AWS usage collection was blocked by SSO expiry.

Private recipient lists, raw state, account IDs and detailed logs are excluded from this guide. Implementation references are [runtime Terraform](../infra/main.tf), [foundation Terraform](../infra/cicd/main.tf), [permissions](../infra/permissions.tf), [Excel reporting](../src/workbook.py) and [workflows](05_GitHub_Workflows.md).
