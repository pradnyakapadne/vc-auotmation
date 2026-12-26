# AWS resource ownership scanner

[First deployment guide](FIRST-DEPLOYMENT.md) · [Bootstrap CLI](bootstrap.py) · [Example configuration](config.yaml) · [Resource catalog](policies.yml)

A single-account Cloud Custodian scanner checks the selected regions and eligible global resources, then sends one ownership report through SES. The HTML and plain-text sections show coverage, operational state, likely creation method and review actions. Existing tags are preserved. Uncertain ownership and infrastructure-as-code findings require human review.

## Start here

Use a clean clone of this repository. Follow the first deployment guide to prepare the private YAML, SSO profiles and protected release environments. Use Python 3.12 and the pinned dependencies.

~~~powershell
python bootstrap.py preflight --profile CLIENT_READ
~~~

Open the ignored `report.md` for findings and a command derived from the results. Preflight makes metadata reads only. Deploy is interactive with separate foundation and ECR approvals. Publish the image through GitHub, then use finish for the full runtime plan. First deployment leaves the daily schedule disabled and the scanner read-only.

## What lives where

| Location | Purpose |
|---|---|
| config.yaml | Synthetic build and validation inputs. Store the client YAML privately. |
| policies.yml | Native resource variants and reviewed inventory permissions grouped by parent service. |
| src/ | Lambda inventory, ownership evidence and email rendering. |
| email-template.html | Email layout and reading guide. |
| infra/cicd/ | State bucket and tightly scoped GitHub federation and roles. |
| infra/ | ECR, Lambda, logs, SES permissions and disabled scheduling. |
| .github/workflows/ | Approved image publication, digest deployments and reviewed infrastructure updates. |

The client repository starts from a sanitized code snapshot. The original POC, historical documents, populated configuration, state, plans, credential files and earlier test evidence stay separate.
