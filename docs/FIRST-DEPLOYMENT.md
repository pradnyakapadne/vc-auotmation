# First deployment | Client operator walkthrough

Use this guide in a clean clone of **pradnyakapadne/vc-auotmation** on main. The first operator uses temporary AWS SSO credentials. After setup, GitHub uses OIDC. Terraform records the foundation separately from the scanner. The installer is for a new standalone client installation.

**Order** — Private settings → read-only checks → Terraform foundation → Terraform ECR → GitHub image publication → Terraform scanner → separately approved verification.

**If the first manual run already sent a good email, skip installation.** Check [handover](#handover) and the [operations guide](06_Operations_Guide.md). A later preflight that finds the scanner is expected. Do not recreate it or run another scan to clear an old message in report.md.

## Find your place

- **New installation:** begin with step 1.
- **Foundation applied, ECR still empty or absent:** check [the approval prompts](#exactly-what-to-type-at-the-two-prompts) and [troubleshooting](#troubleshooting).
- **Image published:** verify the [digest](#find-the-correct-image-reference) and continue with step 6.
- **First report received:** use the [handover checklist](#handover). A bootstrap rerun cannot confirm email delivery.

## What happens first?

| Where you work | What you do | What tells you to move on |
|---|---|---|
| Local PowerShell | Check the account and GitHub settings. | The report has no BLOCK or UNKNOWN checks. A client reviewer confirms the REVIEW items. |
| Local PowerShell | Approve the foundation, then review the separate ECR plan. | The state bucket, release roles and empty image repository exist. |
| GitHub Actions | Publish the reviewed image. | The successful run summary shows a verified digest. |
| Local PowerShell | Review and approve the runtime. | Terraform reports runtime applied. The schedule and owner writes are off. |
| AWS console | Verify the result. Obtain separate approval before any test or schedule activation. | One approved scan has matching logs and a received report. |

**Why split the work?** Terraform keeps a record of the resources it manages, called state. The foundation creates a private bucket to hold the runtime record. ECR is a private shelf for Docker images. Lambda needs an image from that shelf before it can start. A regular Terraform update workflow checks that the scanner already exists, so the first installation starts locally.

**Decide who does what.** The operator checks the plan. The client approves the target account, permissions, estimated five-day cost and operational effects of each change. A GitHub reviewer approves image publication. Pause at every gate until the right person approves it. The examples use CLIENT_READ for inspection and CLIENT_INSTALL for the authorized operator. Substitute actual local profile names. Never enter a password, access key or MFA code in bootstrap.py.

Read the [configuration reference](04_Configuration_Guide.md) before editing the private file. Keep the [GitHub walkthrough](05_GitHub_Workflows.md) open during publication. All commands below start in the repository root.

## 1. Prepare the operator workstation

- Obtain the client's authorized account, workload scope and named AWS CLI profiles. Use a read profile for discovery and a separately approved deployment profile for changes. IAM role creation needs explicit IAM permissions. An elevated profile name alone cannot prove access.
- Install Python 3.12, Git, AWS CLI v2, GitHub CLI and Terraform 1.15.6. Use a private workstation and encrypted storage. The provider version is pinned in both Terraform lock files.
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

### Check the account before giving Terraform access

Use the same client checkout for the entire installation. If your profile is missing, ask the client which SSO permission set to use and configure it with AWS CLI v2. In the repository root, set the following PowerShell variables. They last until you close this window.

~~~powershell
$read = 'CLIENT_READ'
$install = 'CLIENT_INSTALL'
aws sso login --profile $read
aws sts get-caller-identity --profile $read --query Account --output text
git status --short --branch
git check-ignore config.private.yaml report.md .bootstrap/target.json
~~~

Compare the account number privately with the client's AWS console. Stop if it differs. The three private paths should appear under git check-ignore, and git status should show a clean main. Save configuration changes only in the ignored file. Never copy an old .bootstrap, .terraform or terraform.tfstate into a fresh client deployment.

### Review the settings together

| Field | How to decide |
|---|---|
| aws.account_id | Copy the full 12 digits, including any leading zero. Quote the value so YAML keeps it as text. |
| aws.home_region | Use ap-south-1 for this first installation. This is where the scanner and SES operate. |
| aws.regions and include_global | Confirm every workload region and whether global checks are permitted. An enabled region alone does not authorize scanning. |
| services | Copy exact parent names from policies.yml. Changing a group can change the IAM plan. |
| ownership | Preserve the approved tag key and exact domains including the leading @. Keep auto_tag false. SSO identity is evidence for a reviewer. |
| schedule | Set enabled to false. The example expression means every day at 5:30 PM India time once enabled. |
| report | Use the approved addresses. With SES sandbox restrictions, verify the recipients too. |

To refresh the private YAML secret without pasting its contents into a command line, sign in with the repository administrator's GitHub CLI and run the following **only when approved to update the secret**. Check the destination shown by gh repo view first.

~~~powershell
gh repo view --json nameWithOwner,visibility
cmd.exe /d /c "gh secret set CLIENT_CONFIG_YAML < config.private.yaml"
~~~

This sends the file directly as standard input. Keep one final LF newline. To avoid a different image revision on Windows, do not open and resave the file between publication and installation.

## 2. Set up repository access and approvals

Under **Settings → Secrets and variables → Actions** add the following repository-level entries. Keep access restricted to trusted maintainers. Keep the GitHub release switch false until a specific release is authorized.

| Kind | Name | When | Value |
|---|---|---|---|
| Secret | AWS_ACCOUNT_ID | Before preflight | The client account, identical to the quoted AWS account in the private YAML. |
| Secret | CLIENT_CONFIG_YAML | Before preflight | Entire private YAML. Preserve its formatting. |
| Secret | BOOTSTRAP_IMAGE_URI | After publication | Full repository URI ending in @sha256 followed by a colon and the digest. |
| Variable | AWS_RELEASE_ENABLED | Before preflight | Lowercase false. Set to true for an approved manual release. |

Use **Settings → Environments** to create `vc-image-publish`, `vc-terraform-plan` and `vc-terraform-apply`. Restrict each to reviewed main deployments and require reviewers. Confirm branch protections and prevent self-approval where available. Verify the protected environments are available under the repository plan. Give the operator permission to inspect repository settings, environment protections, Actions permissions, secret names and variables through GitHub CLI. Avoid duplicating configuration in environment overrides. The script checks names, status and presence; GitHub keeps secret contents hidden. Confirm their values privately. GitHub sign-in uses short-lived credentials.

Check the repository's OIDC subject format in GitHub. The default uses the owner and repository IDs returned by GitHub. Verify the exact owner, IDs and environment shown in the Terraform plan. Use `--legacy-subject` only for a confirmed name-only subject. Stop for customized subjects. The IAM role conditions bind the exact environment and audience. The existing AWS GitHub provider needs the sts.amazonaws.com audience. If confirmed absent, `--create-oidc-provider` adds its creation to the separately approved foundation plan.

[GitHub OIDC subject formats](https://docs.github.com/en/actions/reference/security/oidc) · [Environment protection](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) · [Secrets metadata](https://docs.github.com/en/rest/actions/secrets) · [Variable metadata](https://docs.github.com/en/rest/actions/variables)

### How GitHub gets into AWS

The client already has a GitHub identity provider. Leave provider creation off when the account check shows PASS. An approved GitHub job presents a short-lived identity token. AWS checks the issuer (GitHub), audience (sts.amazonaws.com), and subject (the exact repository and environment) before granting that job temporary permissions.

1. Under Settings, check the three environments above. Confirm reviewers by name, and confirm only main may deploy. An environment name is a permission boundary, not an Actions variable.
2. Check the owner and repository IDs privately with the following read-only command. Compare the names and numbers with the IAM trust subject row in report.md.
3. In the foundation plan, look at the three role trust policies. For each role, replace the placeholder at the end of the subject with that job's exact environment name. Terraform does this for you. Stop if you see a wildcard or the old POC repository.
4. Keep this repository's OIDC settings and the selected subject format consistent. A trust mismatch prevents GitHub sign-in even if the local AWS login works. Use the legacy switch only for a confirmed legacy repository.

~~~powershell
gh api 'repos/{owner}/{repo}' --jq '{name:.full_name,owner_id:.owner.id,repo_id:.id}'
~~~

[How GitHub signs into AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws) · [OIDC subject formats](https://docs.github.com/en/actions/reference/security/oidc)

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

### Understand the result

Open report.md in your editor. Each run replaces it. Archive the previous report in an approved private location if you need historical evidence.

- **BLOCK** gives the failing check, what happened and how to fix it. **UNKNOWN** means the operator lacks evidence. Both stop installation.
- **REVIEW** needs a person to confirm the assumption, such as public repository visibility or an OIDC subject. It does not mean AWS rejected a call.
- **NEW** is expected for a fresh installation. **FOUND** means you must confirm who manages that resource. **LATER** includes the image URI before the first publication.
- **Plan ready for review** is the normal --plan-only outcome. **Approval paused** means no apply was approved for that stage. Neither is a failed deployment.
- **Existing function detected** means the first-install path is finished or an installation already exists. Confirm the Terraform records before using maintenance workflows.

Use the deployment profile for a plan or apply. A read-only profile can see the inventory and still lack IAM creation or state-lock permissions. The preflight sample checks discovery and does not validate the future scanner role.

### Save a separate health report for an existing deployment

After a successful first scan, use this only when the client authorizes read-only checks. This command saves the result to a different ignored file. It preserves the previous report and performs no installation.

~~~powershell
python bootstrap.py preflight --config .\config.private.yaml --profile CLIENT_READ --report report-health.md
Get-Content .\report-health.md
~~~

For a scheduled run, compare the time zone and the scheduler's enabled status in the console. Changing the file alone cannot activate the schedule. The first-deployment script rejects an enabled schedule.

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

### Exactly what to type at the two prompts

First confirm the account using the 12 digits only. Then review the saved plan. Open a **second** PowerShell window with the same operator login and run the command shown in report.md, for example:

~~~powershell
terraform -chdir=".bootstrap\YOUR_ACCOUNT_ID\ap-south-1\infra\cicd" show bootstrap.tfplan
~~~

Replace YOUR_ACCOUNT_ID and run this from the client checkout root. Use the final folder printed by the script for each stage. Never post the full output to chat. The plan contains infrastructure details.

| Stage | Normal first plan | Approval format |
|---|---|---|
| foundation | 13 additions with an existing GitHub provider. Expect one extra only when creation is explicitly approved. One state bucket, six safeguards, three IAM roles and three permission policies. | APPLY foundation YOUR_ACCOUNT_ID |
| repository | Three additions. The ECR repository, expiry rule for old untagged images and Lambda image-read policy. | APPLY repository YOUR_ACCOUNT_ID |
| runtime | Nine additions after publication. Lambda, two roles, two policies, a log group, invocation settings, a schedule and its group. | APPLY runtime YOUR_ACCOUNT_ID |

These are expected counts, not an approval by themselves. Check the actual addresses and permissions. At an apply prompt enter **all three words** exactly, with the actual account number. Typing only APPLY or pressing Enter pauses the operation. The script asks separately before each saved plan. Never approve deletes or replacements during a first installation.

Once you see “foundation: applied”, that stage is complete. The same command moves on to the repository. If it stops **before** ECR creation, preserve .bootstrap and check state first. For a healthy foundation, a repeated deploy should show “foundation: no changes.” If it proposes all the foundation items again, stop and contact the state owner.

## 5. Publish the first image in GitHub

After release approval, set AWS_RELEASE_ENABLED to true. In Actions select the application workflow on main and dispatch **publish**. Leave the digest input blank. Approve the image environment. Publication uploads a private image containing the client YAML. Limit ECR read access accordingly. Keep the main revision, policies and private YAML unchanged during these steps.

Copy the verified sha256 digest from the job summary. Set the repository secret BOOTSTRAP_IMAGE_URI to the full URI. Use the full address printed by the installer, replacing the account and digest placeholders.

~~~text
<account-id>.dkr.ecr.ap-south-1.amazonaws.com/custodian-poc/scanner@sha256:<64 lowercase hex digits>
~~~

Run preflight again. Resolve any new blocker. GitHub does not expose the secret value. The local finish step verifies the digest against the image published for the exact commit and the YAML plus policies hash.

For the exact GitHub fields and approval screen, see [Publish an image](05_GitHub_Workflows.md#publish-an-image).

### Find the correct image reference

1. Go to Actions, open the reviewed application workflow run and read its **Summary**. Use the digest printed after the ECR verification. It starts with sha256: and has 64 hexadecimal characters after the colon.
2. In the Mumbai ECR console open the scanner repository. Match the digest to the approved run and the same main commit. The friendly image tag is different from the digest.
3. For BOOTSTRAP_IMAGE_URI use the entire address shown above. For the local --digest argument use **only** sha256: and the 64 characters. Verify the secret name under repository Actions secrets.
4. Rerun preflight after publication. A present ECR repository is expected now. If the file or main revision changed since publication, stop and review a fresh image release. The application workflow's deploy option updates an existing Lambda and cannot install the initial function.

## 6. Finish runtime creation

Use the next command from the report and substitute the approved digest. Inspect the entire plan including the Lambda image, the IAM read actions, SES recipients, logging, schedule and client account. Approve separately before applying.

~~~powershell
python bootstrap.py finish --profile CLIENT_INSTALL --digest sha256:REPLACE_WITH_VERIFIED_DIGEST
~~~

The operator creates the scanner using the approved image. Terraform refuses a runtime plan with changes to the three initial ECR entries. The daily schedule must remain disabled. Subsequent updates use the existing application and infrastructure workflows. Runtime CI checks existing state before proposing changes. Restore AWS_RELEASE_ENABLED to false when the release window closes.

### Recovery

The local client copy must stay separate from the POC. Preserve its original foundation record and the generated workspace marker. A missing role with an existing bucket, a bucket collision, or a partial runtime requires state review. The private bootstrap folder contains an exact copy of the reviewed YAML. Restrict its access and keep a protected client backup. If an operator stops at an approval prompt, rerun preflight. The command regenerates the plan and asks for approval again.

For a failed GitHub sign-in, run <code>gh auth status</code> and inspect repository permissions. For an AWS session error, renew each approved SSO login. For a mismatched tag or digest, verify the main revision and SHA256 of the exact client YAML followed by policies.yml. Never use a mutable latest tag. A changed release needs new review.

### What success looks like

The terminal must show “runtime: applied”. A previous report may only describe discovery before the installation. Check the actual region, digest, read permissions and disabled schedule in the AWS console. Lambda creation alone does not confirm email delivery. The approval to deploy does not cover a scan, another image publish, changing tags, cleanup or enabling the daily run.

## Troubleshooting

### Example from an installation

A successful foundation followed by a repository error means the bucket and GitHub roles can already exist. Check the saved local foundation record before resuming. A known first-run issue was the S3 backend argument expected_bucket_owner. Current code uses the supported account allowlist and keeps independent bucket owner checks. The scanner state is separate from the foundation. A first repository plan can start with an empty runtime state after verifying S3 ownership, location, state absence and lock status.

Example of the diagnostic in a private report:

~~~text
repository -> terraform init -> exit 1
expected_bucket_owner
~~~

Here, installation stopped while connecting to the backend. Creating a new bucket would not address that error. Use the reviewed code and preserve the bucket and its records.


Read **Blockers** in report.md before repeating anything. If Terraform failed, look for the phase, command, exit code, AWS error category, resource and file or line when available. A filtered diagnostic deliberately omits raw provider responses, settings and plans. A Python exception name alone does not mean AWS access was denied.

| You see | What it means | What to do |
|---|---|---|
| TokenRetrievalError, ExpiredToken, or SSO session expired | The local session needs renewal. | Log in again with aws sso login using the exact profile, verify the account and repeat preflight. |
| UNKNOWN or AccessDenied | The check could not confirm a setting. | Check the API in the evidence column. Use an approved fallback for preflight or request the specific missing read. |
| GitHub HTTP 403 or 404 | The account may lack metadata access, or the setting is absent. | Check gh auth status, the client repo, Actions metadata permissions, environment names and reviewers. |
| terraform init and an invalid backend option | Older bootstrap versions passed an unsupported bucket option. | Verify the reviewed fix on main, the pinned CLI and the correct checkout. Keep all state and bucket ownership checks. |
| terraform state fails on an empty first install | Runtime state is first written by the ECR apply. | Use the reviewed first-run fix. A permission error or missing state after ECR creation still requires investigation. |
| Paused before apply | You used --plan-only, declined, or typed an incomplete phrase. | Inspect the private saved plan. Repeat the stage only after approval. The script creates a fresh plan. |
| terraform apply failed or was interrupted | Part of this stage may already exist. | Check Terraform state and real resources with the client. Stop before retrying, importing, deleting anything or changing locks. |
| ECR mismatch, image not found | The account, commit, digest or configuration bytes differ. | Compare the release summary, main revision, LF endings, policies.yml and ECR tag. Re-publish only with separate approval. |

For an error with little context, use the read-only preflight with --debug and check the section names. Debug never turns on raw Terraform debugging. For a Terraform error, ask an authorized operator to inspect the private working folder. Keep provider logs and saved plan files off GitHub. A successful earlier phase remains in place if a later one fails.

## Handover

Keep the approved deployment records in the client workspace and verify read-only status before ongoing operations.

### Cost of the first five days

Record the reviewed main commit, image digest, operator, approval references and report receipt time in the client's private records. Verify who holds the local foundation state backup. For an existing scanner, start at the [operations guide](06_Operations_Guide.md) before using the release workflows. Do not run finish again as a test.

Request separate approval for a manual scan and confirm that one report arrives, unresolved findings remain under review, coverage is complete or clearly marked partial, and owner values stay intact. Check the first scheduled execution separately after activation approval. Client SES verification and read permissions are prerequisites. Scanner permissions and actual regional duration still need live verification.

The five-day estimate for an empty repository and small Terraform objects is under USD 0.01 at light usage. With 1–2 GB of image storage, five 1 GB runs of 1–15 minutes each, one recipient per run and light logs, allow roughly USD 0.02–0.12. Check CI billing, retries, taxes and client-specific volume separately.

[SES sandbox](https://docs.aws.amazon.com/ses/latest/dg/request-production-access.html) · [Lambda rates](https://aws.amazon.com/lambda/pricing/) · [ECR storage](https://aws.amazon.com/ecr/pricing/) · [S3 requests](https://aws.amazon.com/s3/pricing/) · [SES pricing](https://aws.amazon.com/ses/pricing/)
