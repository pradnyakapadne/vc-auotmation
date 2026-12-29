# Costing guide

**For one scan each day, the example cost is about USD 0.23 per month or USD 2.83 per year.**

This estimate includes the scanner, image storage, logs, email delivery, scheduling and Terraform storage. It uses the last available three-minute test as the example runtime.

Prices were checked on 29 December 2026. These are estimates before taxes, credits and free allowances. Actual storage sizes and the complete testing bill could not be verified because AWS access was unavailable during the costing review.

## 1. Estimated total cost

| How long we run the solution | Estimated total |
|---|---:|
| **1 day** | **USD 0.008** |
| **1 week — 7 days** | **USD 0.054** |
| **1 month — 30 days** | **USD 0.23** |
| **1 year — 365 days** | **USD 2.83** |

For planning, allow around **USD 0.25 per month** with the usage below. This is an example budget, not a spending limit. More scans or retained images will increase it.

## 2. What this estimate assumes

| Item | Value used | Why we used it |
|---|---|---|
| Scanning frequency | Once every day | A simple daily-reporting scenario |
| Lambda runtime | About 3 minutes per scan | The successful test described in the project evidence |
| Lambda memory | 1 GB | Terraform setting and earlier verification |
| Email recipients | 3 people | Local configuration inspected during the review |
| Container images stored | 1 GiB total | Planning assumption; replace with measured unique image data |
| Excel attachment | Up to 1 MiB per recipient per scan | Planning allowance; actual attachment size needs measuring |
| Logs generated | 1 MiB per scan, kept for 14 days | Small logging allowance and configured retention |
| Terraform files stored | 5 MiB, including older versions | Planning allowance for deployment records |
| S3 requests | 10 writes/lists and 100 reads per day | Small allowance for scanning and deployment activity |

The local configuration had scheduling disabled when reviewed. The table above assumes daily reporting is enabled. The actual AWS schedule state still needs confirmation.

## 3. Where the money goes

Each row includes the relevant storage or request charges. Amounts are rounded; the total is calculated before rounding.

| Resource or service | What it does | 1 day | 1 week | 1 month | 1 year |
|---|---|---:|---:|---:|---:|
| Lambda | Runs the resource checks | USD 0.0030 | USD 0.0210 | USD 0.0900 | USD 1.0951 |
| ECR | Stores the scanner image | USD 0.0033 | USD 0.0233 | USD 0.1000 | USD 1.2167 |
| SES | Sends the report and Excel attachment to three people | USD 0.0007 | USD 0.0046 | USD 0.0195 | USD 0.2378 |
| CloudWatch Logs | Records execution and error details | USD 0.0007 | USD 0.0047 | USD 0.0200 | USD 0.2438 |
| S3 | Stores Terraform records and covers the request allowance | USD 0.0001 | USD 0.0007 | USD 0.0028 | USD 0.0343 |
| EventBridge Scheduler | Starts the daily scan | Less than USD 0.0001 | Less than USD 0.0001 | Less than USD 0.0001 | USD 0.0004 |
| IAM roles and policies | Give Lambda and GitHub their approved permissions | USD 0 | USD 0 | USD 0 | USD 0 |
| OIDC connection | Lets GitHub obtain temporary AWS access | USD 0 | USD 0 | USD 0 | USD 0 |
| Existing CloudTrail Event History | Helps investigate who created resources | USD 0 | USD 0 | USD 0 | USD 0 |
| **Total** | **All components in this example** | **USD 0.0077** | **USD 0.0542** | **USD 0.2324** | **USD 2.8281** |

A value shown as “less than USD 0.0001” is a small charge that would otherwise round to zero.

The Terraform setup contains one scanner Lambda, one ECR repository, one log group, one schedule and schedule group, one deployment-state bucket, two runtime roles and three GitHub roles. Their policies, bucket protections and encryption settings are included in the components above. The existing SES identity is used for sending email.

There is no dedicated always-running EC2 server, NAT gateway, Step Functions workflow, DynamoDB lock table or customer-managed KMS key in this setup. The Excel report is generated in Lambda memory and attached to the email.

## 4. What did one successful test cost?

A three-minute scan at 1 GB costs approximately **USD 0.003 in Lambda compute**.

Sending its email to three people adds approximately **USD 0.0003**. Our Excel attachment allowance adds approximately **USD 0.00035**.

Together, those items are about **USD 0.00365 per successful run**, plus its share of logs, storage and API requests.

The attachment amount is a forecast for the Excel release. Earlier HTML-only emails did not necessarily incur it. The cost of all previous tests is unverified because the complete invocation count and billed durations were unavailable.

Failed runs and retries can also cost money. A run lasting the full configured 15-minute limit would cost approximately **USD 0.015 in Lambda compute** before allowances.

## 5. What costs money if we stop scanning?

Stored images and Terraform records continue to occupy space. Existing logs remain until their retention period ends.

| Situation | Example cost per month |
|---|---:|
| No scans, after old logs expire, keeping the assumed images and state | About USD 0.10 |
| One three-minute scan daily, including all example allowances | About USD 0.23 |

Disabling the timer stops scheduled runs. Closing the GitHub release gate affects releases; it does not stop a separately enabled timer.

## 6. What can increase the cost?

| Change | Effect |
|---|---|
| More scans | More Lambda runtime, logs, requests and email |
| Longer scans or more Lambda memory | More compute usage |
| More email recipients or larger attachments | More SES delivery/data usage |
| Keeping old releases | More ECR storage |
| Keeping older Terraform state versions | More S3 storage |
| More regions or resource types | Potentially longer scans and more API calls |

For example, retaining 5 GiB of unique image data costs about **USD 0.50 per month for ECR alone**, compared with USD 0.10 for 1 GiB. Shared image layers should be counted once.

GiB and MiB measure stored data. For a rough comparison, 1 GiB is about 1 GB and 1 MiB is about 1 MB.

Old untagged images expire after 14 days in the current setup. Tagged releases can remain indefinitely. Saved Terraform plans expire after seven days; older state versions can continue accumulating.

## 7. What is separate from this scanner estimate?

The EC2 instances, EBS volumes and other workloads shown in the report have their own AWS costs. Scanning them does not make those existing workload costs part of the scanner's hosting cost.

Any EC2/EBS resources created specifically for testing need a separate calculation using instance type, disk size and exact time retained. Those inputs were not verified in the costing review.

The public repository uses standard GitHub-hosted Ubuntu runners. Their compute is free under GitHub's documented public-repository rule. Private repositories, larger runners and artifact/cache storage have separate billing rules. [GitHub billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

## 8. Why might the AWS bill be lower?

AWS service allowances or promotional credits may cover eligible usage. For example, AWS publishes Lambda and Scheduler monthly allowances. Other workloads in the account can consume those allowances too.

The tables use normal usage prices so they remain useful after allowances are used. Remaining credits, billing currency and taxes were not verified.

## 9. How to make the estimate exact

Ask the operator to collect these numbers for the same date range:

| Number to collect | Where to check |
|---|---|
| Invocation count, memory and billed execution time | Lambda logs and CloudWatch metrics |
| Unique compressed image data retained over time | ECR image/layer information |
| Current and older Terraform object versions | S3 state bucket |
| Log bytes ingested and stored | CloudWatch |
| Successful recipient deliveries and attachment bytes | SES and application evidence |
| Actual schedule state | EventBridge Scheduler |
| Final charges, allowances and credits | AWS Billing or Cost Explorer |

Keep detailed billing evidence in private client storage. A current storage snapshot cannot establish historical storage charges.

## Price references

The calculation uses Mumbai rates of USD 0.0000166667 per Lambda GB-second, USD 0.20 per million Lambda requests, USD 0.10 per GB-month of private ECR storage and USD 0.025 per GB-month of S3 Standard storage. The S3 request allowance uses USD 0.005 per thousand writes/lists and USD 0.0004 per thousand reads.

Sources are the [Lambda regional price file](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSLambda/current/ap-south-1/index.json), [ECR regional price file](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonECR/current/ap-south-1/index.json) and [S3 regional price file](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonS3/current/ap-south-1/index.json).

CloudWatch uses USD 0.67 per GB ingested and USD 0.03 per GB-month stored in this example. [CloudWatch regional price file](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonCloudWatch/current/ap-south-1/index.json)

SES uses a la carte pricing of USD 0.10 per thousand recipient deliveries and USD 0.12 per GB of attachment data. Verify the client's SES plan because other plans have different rates. [SES pricing](https://aws.amazon.com/ses/pricing/)

Scheduler uses USD 1 per million invocations before its published allowance. Existing CloudTrail Event History viewing is free. [Scheduler pricing](https://aws.amazon.com/eventbridge/pricing/) · [CloudTrail Event History](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html)
