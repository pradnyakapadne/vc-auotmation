# First deployment | Client operator walkthrough

Use this guide in a clean clone of **pradnyakapadne/vc-auotmation** on main. The first operator uses temporary AWS SSO credentials. After setup, GitHub uses OIDC. Terraform records the foundation separately from the scanner. The installer is for a new standalone client installation.

**Order** — Private settings → read-only checks → Terraform foundation → Terraform ECR → GitHub image publication → Terraform scanner → separately approved verification.

## 1. Prepare the operator workstation

- Obtain the client's authorized account, workload scope and named AWS CLI profiles. Use a read profile for discovery and a separately approved deployment profile for changes. IAM role creation needs explicit IAM permissions. An elevated profile name alone cannot prove access.
- Install Python 3.12, Git, AWS CLI v2, GitHub CLI and Terraform 1.15.6. Use a private workstation and encrypted storage. The lock files pin AWS provider 1.15.6.
- Clone the client repository into an empty folder. Protect the main branch. Avoid copying an existing POC checkout or using a Terraform workspace from another account.

~~~powershell
git clone https://github.com/pradnyakapadne/vc-auotmation.git
cd vc-auotmation
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --require-hashes -r requirements.lock
python -m pip install tzdata
terraform version
gh auth login --hostname github.com --web
gh auth status
aws configure list-profiles
Copy-Item config.yaml config.private.yaml
~~~

Edit only the ignored `config.private.yaml`. Set the approved account as a **quoted 12-digit string**, Mumbai as the home region, approved workload regions, selected service groups, allowed email suffixes, SES sender and recipients. Save UTF-8 without BOM, LF line endings and one final newline. Keep the schedule disabled and ownership writes disabled. Store no AWS keys in the YAML. The time expression is 17:30 Asia/Kolkata by default.

Verify the sender or its domain in Mumbai. In the SES sandbox verify recipients as well. Confirm the client accepts identity suggestions for manual review. Discovery can identify stack tags or deployment tooling. Creation history alone cannot establish who manages the resource today.

## 2. Set up repository access and approvals

Under **Settings → Secrets and variables → Actions** add the following repository-level entries. Keep access restricted to trusted maintainers. Keep the GitHub release switch false until a specific release is authorized.

| Kind | Name | When | Value |
|---|---|---|---|
| Secret | AWS_ACCOUNT_ID | Before preflight | The client account, identical to the quoted AWS account in the private YAML. |
| Secret | CLIENT_CONFIG_YAML | Before preflight | Entire private YAML. Preserve its formatting. |
| Secret | BOOTSTRAP_IMAGE_URI | After publication | Full repository URI ending in @sha256 followed by a colon and the digest. |
| Variable | AWS_RELEASE_ENABLED | Before preflight | Lowercase false. Set to true for an approved manual release. |

Use **Settings → Environments** to create `poc-image-publish`, `poc-terraform-plan` and `poc-terraform-apply`. Restrict each to reviewed main deployments and require reviewers. Confirm branch protections and prevent self-approval where available. Verify the protected environments are available under the repository plan. Give the operator permission to inspect repository settings, environment protections, Actions permissions, secret names and variables through GitHub CLI. Avoid duplicating configuration in environment overrides. The script checks names, status and presence; GitHub keeps secret contents hidden. Confirm their values privately. GitHub sign-in uses short-lived credentials.

Check the repository's OIDC subject format in GitHub. The default uses the owner and repository IDs returned by GitHub. Verify the exact owner, IDs and environment shown in the Terraform plan. Use `--legacy-subject` only for a confirmed name-only subject. Stop for customized subjects. The IAM role conditions bind the exact environment and audience. The existing AWS GitHub provider needs the sts.amazonaws.com audience. If confirmed absent, `--create-oidc-provider` adds its creation to the separately approved foundation plan.

[GitHub OIDC subject formats](https://docs.github.com/en/actions/reference/security/oidc) · [Environment protection](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) · [Secrets metadata](https://docs.github.com/en/rest/actions/secrets) · [Variable metadata](https://docs.github.com/en/rest/actions/variables)

## 3. Run preflight and read report.md

Use the exact profile names you are authorized to use. Log in to an additional fallback only when approved. The following example uses placeholders.

~~~powershell
aws sso login --profile CLIENT_READ
python bootstrap.py preflight --profile CLIENT_READ --deployment-profile CLIENT_INSTALL
Get-Content report.md
~~~

To retry access denials in increasing permission order, append `--fallback-profile CLIENT_POWER_READ --fallback-profile CLIENT_IAM_READ`. The script checks the AWS account before reads with each new profile. The deployment profile flag only proposes a command in the report. Actual deployment accepts one explicit profile and repeats preflight.

| Option | Purpose |
|---|---|
| --config PATH | Override the ignored private YAML location. |
| --report PATH | Write a client-private Markdown report. Default is report.md in the checkout. |
| --debug | Print operation and result summaries. Credentials, raw API payloads and Terraform plans stay out of this trace. |
| --offline | Validate the local YAML and native policies. AWS and GitHub remain unverified. |
| --plan-only | Pause at the first Terraform plan with changes. Remote initialization and locking can write state metadata. |
| --digest sha256:… | Supply the verified release digest for finish. |
| --help | Show the available stages and switches. |

A quick local exercise is `python bootstrap.py preflight --offline --config config.yaml --debug`. It intentionally returns a hold result. The synthetic account cannot be deployed.

The report covers configuration, region availability, IAM and GitHub access, SES eligibility, Lambda limits, schedules, CloudTrail access, the state bucket, ECR, existing runtime resources and a small Mumbai inventory sample. It does not invoke Lambda, send email or update tags. The AWS read profile may need a fallback to see IAM or SES metadata. GitHub secret access denied is different from a missing secret. Address **BLOCK** or **UNKNOWN**, inspect **REVIEW**, then use the command at the top of the report. A missing BOOTSTRAP_IMAGE_URI is expected before publication.

Exit codes are 0 for a clear review or completed operation, 2 for unresolved checks, 1 for an interruption or error. The report is private and overwritten each run. Keep a protected copy when retaining evidence. Do not attach it to a public issue.

**First time on the client account.** Verify that the console session, the release profiles and the independent account guard are authorized for this client. Read-only discovery can check management APIs and cannot demonstrate future write permissions. Secret names may exist even when their contents are stale. Confirm all three values privately before using them.

## 4. Bootstrap Terraform and the empty ECR repository

Obtain separate approval for each plan. Authenticate the named installation profile only when authorized. The operator needs permissions to create the private bucket and its policies, reviewed IAM roles and inline policies, ECR repository and policies, followed later by runtime infrastructure. Each provider independently checks the account ID. Review the plan using the displayed private folder in another terminal.

~~~powershell
aws sso login --profile CLIENT_INSTALL
python bootstrap.py deploy --profile CLIENT_INSTALL --plan-only
~~~

After review and explicit approval, run the command from the report without `--plan-only`. It regenerates the plan for review. An approval applies only to the exact reviewed plan.

~~~powershell
python bootstrap.py deploy --profile CLIENT_INSTALL
~~~

1. **Foundation** runs the Terraform in `infra/cicd`. It prepares the protected state bucket and GitHub publishing, planning and applying roles. Reuse the existing sign-in provider when available. Review the repository subject, policies, account, state protection and bucket name. Type the displayed account-specific confirmation only after approval.
2. **Repository** initializes the scanner's S3 backend with native state locking. It targets the ECR repository, its lifecycle rule and its Lambda read policy exactly once. This solves the initial dependency on the image. Inspect all three additions and approve separately. The initial ECR plan uses a null image input. The full runtime still requires a verified digest.
3. Preserve the local `.bootstrap/<account>/<region>/infra/cicd/terraform.tfstate` and its backup in client-controlled encrypted storage with the corresponding target marker. This is the foundation record. The scanner state is kept in the new S3 bucket under `state/runtime.tfstate`. Treat both as confidential. Keep plans, local provider files and the private configuration outside Git.

The script refuses plans that update or delete existing managed objects. Declining leaves completed phases in place. Re-run preflight before resuming. For an interrupted apply or a collision with another team's resources, reconcile state with the client. Never delete or overwrite state to bypass a check. The narrow first-run target is an exception for this initial image dependency. Subsequent runtime plans cover the entire stack. [Terraform resource targeting](https://developer.hashicorp.com/terraform/cli/commands/plan#resource-targeting) · [Saved plans](https://developer.hashicorp.com/terraform/cli/commands/apply) · [S3 state](https://developer.hashicorp.com/terraform/language/backend/s3)

## 5. Publish the first image in GitHub

After release approval, set AWS_RELEASE_ENABLED to true. In Actions select the application workflow on main and dispatch **publish**. Leave the digest input blank. Approve the image environment. Publication uploads a private image containing the client YAML. Limit ECR read access accordingly. Keep the main revision, policies and private YAML unchanged during these steps.

Copy the verified sha256 digest from the job summary. Set the repository secret BOOTSTRAP_IMAGE_URI to the full URI. Use the full address printed by the installer, replacing the account and digest placeholders.

~~~text
<account-id>.dkr.ecr.ap-south-1.amazonaws.com/custodian-poc/scanner@sha256:<64 lowercase hex digits>
~~~

Run preflight again. Resolve any new blocker. GitHub does not expose the secret value. The local finish step verifies the digest against the image published for the exact commit and the YAML plus policies hash.

## 6. Finish runtime creation

Use the next command from the report and substitute the approved digest. Inspect the entire plan including the Lambda image, the IAM read actions, SES recipients, logging, schedule and client account. Approve separately before applying.

~~~powershell
python bootstrap.py finish --profile CLIENT_INSTALL --digest sha256:REPLACE_WITH_VERIFIED_DIGEST
~~~

The operator creates the scanner using the approved image. Terraform refuses a runtime plan with changes to the three initial ECR entries. The daily schedule must remain disabled. Subsequent updates use the existing application and infrastructure workflows. Runtime CI checks existing state before proposing changes. Restore AWS_RELEASE_ENABLED to false when the release window closes.

### Recovery

The local client copy must stay separate from the POC. Preserve its original foundation record and the generated workspace marker. A missing role with an existing bucket, a bucket collision, or a partial runtime requires state review. The private bootstrap folder contains an exact copy of the reviewed YAML. Restrict its access and keep a protected client backup. If an operator stops at an approval prompt, rerun preflight. The command regenerates the plan and asks for approval again.

For a failed GitHub sign-in, run <code>gh auth status</code> and inspect repository permissions. For an AWS session error, renew each approved SSO login. For a mismatched tag or digest, verify the main revision and SHA256 of the exact client YAML followed by policies.yml. Never use a mutable latest tag. A changed release needs new review.

## 7. Handover and cost

Request separate approval for a manual scan and confirm that one report arrives, unresolved findings remain under review, coverage is complete or clearly marked partial, and owner values stay intact. Check the first scheduled execution separately after activation approval. Client SES verification and read permissions are prerequisites. Scanner permissions and actual regional duration still need live verification.

The five-day estimate for an empty repository and small Terraform objects is under USD 0.01 at light usage. With 1–2 GB of image storage, five 1 GB runs of 1–15 minutes each, one recipient per run and light logs, allow roughly USD 0.02–0.12. Check CI billing, retries, taxes and client-specific volume separately.

[SES sandbox](https://docs.aws.amazon.com/ses/latest/dg/request-production-access.html) · [Lambda rates](https://aws.amazon.com/lambda/pricing/) · [ECR storage](https://aws.amazon.com/ecr/pricing/) · [S3 requests](https://aws.amazon.com/s3/pricing/) · [SES pricing](https://aws.amazon.com/ses/pricing/)
