# Where to look in the repository

Start with the symptom. If the email is hard to read, open the template. If a service is missing, first check the private selection and coverage section. Adding another service name to the Python code would bypass the catalog design.

| File | What happens there | When to open it |
|---|---|---|
| [bootstrap.py](../bootstrap.py) | Checks inputs and readiness, writes a private report, then guides first creation in approved phases. | Installation stops, an approval prompt is unclear or a read check failed. |
| [config.yaml](../config.yaml) | Example structure with dummy data. | Prepare a private file using the [key reference](04_Configuration_Guide.md). |
| [policies.yml](../policies.yml) | Groups native Custodian resource names and inventory permissions. | Confirm a variant exists and whether its scope is regional, global or both. |
| [handler.py](../src/handler.py) | Checks account and revision, creates inventory managers, collects findings and calls SES. | A scan stops or a group returns partial coverage. |
| [ownership.py](../src/ownership.py) | Interprets missing tags, deployment markers, creation events and assumed role sessions. | An owner is missing or the proposed management method needs explanation. |
| [report.py](../src/report.py) and [email template](../email-template.html) | Calculate coverage and totals, then render plain text and HTML. | A label, count or section needs review. Keep template placeholders synchronized with the renderer. |
| [Dockerfile](../Dockerfile) and [dependency lock](../requirements.lock) | Package the application and pinned dependencies for Lambda. | A build or dependency audit fails. |
| [Foundation](../infra/cicd/main.tf) | Creates the private state bucket and sets up federated access. | Investigate trust or a first-install state issue with the foundation owner. |
| [Runtime](../infra/main.tf) and [permissions](../infra/permissions.tf) | Define the running scanner, schedule, log settings and AWS access. | Review permission changes, report delivery or a proposed timer change. |
| [Application workflow](../.github/workflows/application.yml) | Validates, packages, publishes and switches code. | Release a code change or recover an earlier image. |
| [Infrastructure workflow](../.github/workflows/infrastructure.yml) | Validates Terraform and manages a reviewed saved plan for the installed runtime. | Review a settings or infrastructure change. |

## What changes with each release?

| Example request | Files or settings to review | Next step |
|---|---|---|
| Change the subject or layout | Report renderer and HTML template | Publish the image, then switch Lambda after approval. |
| Add an approved recipient | Private YAML, GitHub secret and SES verification | Publish and deploy the image after the one-time migration. |
| Include another supported group | Private selection, catalog variants and role permissions | Review inventory access and run the combined release process. |
| Change which GitHub job can assume a role | Foundation trust and protected environment | Obtain separate foundation review before changing trust. |

## Follow an example

Suppose the client asks for a new email column. First check whether the data already exists in `src/handler.py`. Follow the field into `src/report.py` and both email formats. If the change is purely presentation, use the application release. If it needs a new permission, review that permission and the runtime plan too. Use the [workflow decision table](05_GitHub_Workflows.md#choose-your-task).

## Excel attachment

src/workbook.py creates Summary, All resources, Coverage and Read me worksheets using the Python standard library. Cells are explicit text and cannot execute formulas supplied through tags or resource names. The HTML template contains the short summary. The handler sends it with an XLSX attachment using SES SendRawEmail.

## Private working files

The approved private YAML, bootstrap reports, saved plans, local state and target markers belong to the operator. Preserve the foundation backup even after installation. Git holds the definitions. The backup records which actual objects those definitions manage. A new checkout alone cannot recover the foundation state.
