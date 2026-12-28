# Glossary for the scanner team

## Reading the email

| Term | What it means here |
|---|---|
| Cloud Custodian | The open-source software inside Lambda that lists supported AWS resource types. |
| Inventory | Resources the scanner could actually observe during one run. |
| Tag | A key and value attached to a resource. A tag named `owner` might contain a team name. |
| Coverage | Which resource types and locations the scanner could finish checking. Read this before evaluating totals. |
| CloudTrail | AWS activity history. A matching creation event can give clues about who or what created an object. |
| SSO / IAM Identity Center | One company sign-in that provides temporary access to an AWS role. |
| IaC | Infrastructure as code. A team describes resources in files and uses a tool such as Terraform to apply them. |
| SES | Amazon Simple Email Service, the delivery service for the ownership report. |
| Scheduler | The EventBridge timer that can start Lambda at a configured local time. |

## Following a deployment

| Term | What it means here |
|---|---|
| CI / CD | Automated checks on changes, followed by controlled publication and deployment steps. |
| Workflow / job | A workflow is a GitHub recipe. A job is one stage, such as plan or apply. |
| Environment | A named approval boundary for a release job. Its exact name also helps AWS recognize the caller. |
| OIDC | A short-lived proof from GitHub showing which repository and environment requested access. |
| IAM role / trust | A role grants permissions. Its trust policy controls who can use them. |
| Docker image / ECR | The packaged scanner and its private AWS storage location. |
| Commit / digest | A commit identifies reviewed source. A digest identifies the exact published image. Save both. |
| Configuration revision | The image revision identifies all packaged YAML and catalog bytes. The infrastructure revision identifies account, region, service, schedule and catalog settings. Lambda compares the infrastructure revision before scanning. |
| Lambda | The AWS function that runs the packaged scanner when invoked. |
| Terraform plan / apply | A preview of proposed AWS changes, followed by the authorized execution of that preview. |
| State | Terraform's private record matching definitions to real resources. The foundation and runtime have separate records. |
| Rollback | Switch to previously reviewed code that is compatible with the current configuration. |
