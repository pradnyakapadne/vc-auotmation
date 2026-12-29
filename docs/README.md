# AWS ownership scanner | Team handbook

**Already received your first report?** Start with [How to read the email](08_Report_and_Verification.md) and [Operating the scanner](06_Operations_Guide.md). Installation is a one-time task. A report can arrive after a manual invocation even when the timer is off.

## Find the guide for your task

| I want to... | Open this guide | What I should know when finished |
|---|---|---|
| Explain the project to a client | [Purpose and boundaries](01_Scope_and_Approvals.md) | Which resources are reviewed and who decides what to change |
| Walk through the design | [Architecture](02_Architecture_Guide.md) and [editable draw.io](Cloud_Custodian_Architecture.drawio) | How the email arrives and how software changes reach AWS |
| Find the right file | [Repository map](03_Repository_Guide.md) | Which change needs a build, infrastructure review or both |
| Prepare a private client file | [Configuration reference](04_Configuration_Guide.md) | Every key, example, permitted scope and GitHub setting |
| Install in a new approved account | [First deployment](FIRST-DEPLOYMENT.md) | Workstation setup, role trust, Terraform prompts, first image and recovery |
| Make an approved update | [GitHub Actions](05_GitHub_Workflows.md) | Which workflow to run, which input to paste, where to pause and how to restore code |
| Investigate a failure | [Operations](06_Operations_Guide.md) | Where to look before a retry |
| Understand abbreviations | [Glossary](07_Glossary.md) | Plain-language AWS, deployment and report terms |
| Review a real report | [Email and verification](08_Report_and_Verification.md) | What counts mean, how to confirm coverage and what to record |
| Estimate running and release costs | [Costing guide](10_Costing_Guide.md) | Daily, five-day, monthly and yearly estimates with rates, evidence and assumptions |
| Transfer responsibility | [Handover](09_Handover.md) | Which records the next operator needs and how to find them |

For a first installation, read scope, configuration and first deployment in that order. Keep client data, reports, screenshots, approval records and state in client-controlled private storage. Examples here use placeholders. Run commands from the repository root.
