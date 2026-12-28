# GitHub Actions | Which workflow should I run?

**If your first report has arrived and you have no change to make, you are finished.** To check the report, use the [email walkthrough](08_Report_and_Verification.md). GitHub releases change the software or infrastructure. EventBridge Scheduler controls when the report runs.

## Choose your task

| What changed? | What to do, in order | Where to stop |
|---|---|---|
| Documentation only | Review the rendered pages and links. Both workflows filter by file path. | No manual run. |
| A pull request or push to main touches application files | Look for **Application CI and approved release**. It checks bootstrap syntax, audits dependencies, builds a Docker image and validates the bundled sample and policies. | Check the validation job. No release approval needed for these checks. |
| A change touches Terraform, the example YAML or the policy catalog | Look for **Infrastructure CI and approved Terraform deployment**. It checks formatting and validates both Terraform directories without connecting to the state backend. | Inspect validation. A private secret update alone triggers neither workflow. |
| First installation | Use local preflight and deploy, then Application **publish**, then local finish with the digest. | Stop after creation. Any first scan needs its own approval. |
| Python code or email design only, same settings and permissions | Application **publish**, then separately **deploy**. | Confirm the deployed digest. |
| Runtime Terraform only, such as log retention | Infrastructure **plan**, review, then **apply** if approved. | Check the actual job results. No image build for a Terraform-only change. |
| Recipient, sender, owner review rules or report-display setting, after migration | Update the private secret, **publish**, then **deploy**. | Confirm SES verification and the new image digest. |
| Account, regions, services, schedule or policies.yml | **Publish** the image, review the Terraform **plan** and **apply**, then **deploy**. | Arrange an approved pause until infrastructure and image match. |
| Foundation roles, trust or state bucket | Request a separate operator review of `infra/cicd/` and its private state. | The runtime job targets `infra/` only. |
| Restore previous code with identical settings | Application **rollback** using the earlier verified digest. | Check the previous and restored digests. |

A Docker image is the sealed package containing Python, Cloud Custodian, the email template, catalog and private settings. **Publish** puts that package in Amazon ECR, the image store. **Deploy** tells an existing Lambda which package to use next. **Terraform** controls the function settings, permissions, logs and timer. A successful release does not send a test email.

## First release of the SES wildcard and revision change

Follow the [migration procedure](04_Configuration_Guide.md#one-time-migration-to-application-only-email-updates) once. Publish first, apply the reviewed Terraform plan, then deploy. Images from before the migration require the previous environment and cannot be used directly for rollback. Later recipient-only releases use publish and deploy.

## Before clicking Run workflow

1. Check the reviewed commit is still at the tip of `main` in `pradnyakapadne/vc-auotmation`. Compare the account and private settings against the approved change. Freeze changes to main and secrets while releasing. Record the previous working digest and configuration in a private release record.
2. In **Settings > Secrets and variables > Actions**, check the repository secrets `AWS_ACCOUNT_ID` and `CLIENT_CONFIG_YAML`. Terraform also needs `BOOTSTRAP_IMAGE_URI`. Use the [configuration guide](04_Configuration_Guide.md) for values.
3. Under **Settings > Environments**, confirm reviewers and main-only deployment rules for `vc-image-publish`, `vc-terraform-plan` and `vc-terraform-apply`. These names also appear in AWS role trust. GitHub proves the job's identity through OIDC. AWS gives that job temporary permissions. A renamed environment can break sign-in.
4. Get approval for the specific step, including affected resources, permissions, five-day cost estimate and timing. Publication stores a private image. A plan reads state and can store a sensitive plan. Apply can change access or start recurring work. Allow time to review before the next scheduled scan.
5. For the approved window, an administrator sets the Actions **variable** `AWS_RELEASE_ENABLED` to lowercase `true`. This switch allows manual release jobs. It neither enables the daily email nor grants approval. Check each waiting environment independently. Both workflows share a release queue. Finish one run before starting the next.

## Worked example | Change only the email layout

Suppose the team approves larger headings in the email template. After review, merge the template change. Check the application validation job on that exact main commit. In an approved release window choose `publish` and leave `image_digest` empty. Record the verified digest. The existing Lambda still has the earlier layout. After separate approval, choose `deploy` and enter that digest. Check the previous and new values in the job summary. The next authorized email should show the larger headings. After the one-time migration, recipient changes follow the same publish and deploy sequence. Update the private secret before publication.

## Publish an image

1. Open **Actions > Application CI and approved release > Run workflow**. Pick **main**.
2. Set `operation` to `publish`. Leave `image_digest` empty. Click **Run workflow** once. Open the new run.
3. When **Review deployments** appears, confirm the commit, account and purpose with the designated reviewer. Approve only `vc-image-publish` for this publication. Without an effective reviewer rule the job may proceed immediately.
4. The runner validates the private build and looks for its immutable tag in ECR. It can reuse an existing image for that commit and configuration. Check **Summary** for the release ID, reviewed commit and verified ECR digest. Record all three privately. A digest starts with `sha256:` followed by 64 lowercase hexadecimal characters.
5. **First installation only** - form the full `BOOTSTRAP_IMAGE_URI` using the [first deployment guide](FIRST-DEPLOYMENT.md). Run the approved local `finish` step. For an existing installation use the table above. A settings or policy change needs Terraform before switching the image.

## Plan and apply infrastructure

1. Confirm the existing runtime state contains Lambda, ECR and the schedule. The local installer creates these first. Open **Actions > Infrastructure CI and approved Terraform deployment > Run workflow**, select **main** and start it. There are no operation or digest fields.
2. Wait for validation. Authorize `vc-terraform-plan` only for the proposed plan. The job checks the account and existing state, reads AWS and compares it with the desired settings. If there are no differences, **apply** is skipped. Check why if you expected a change.
3. When changes exist, read the addresses and actions in **Summary**. Record the private plan key, version, SHA256 and release ID. A reviewer with authorized private access must obtain that exact S3 version, verify its checksum and inspect it with `terraform show` in the matching initialized operator directory. Keep all output private. Check the schedule, target, email access, permissions, cost and any unexpected resource changes. The workflow blocks deletion and replacement plans.
4. **Stop here for a preview only.** Reject the waiting apply job or cancel the pending run after recording the review. For an approved change select **Review deployments**, choose `vc-terraform-apply` and approve that job in the same run. Plan and apply share one workflow. The second job retrieves the saved version and checks its checksum and configuration revision.
5. Confirm **apply** succeeded. If infrastructure-related YAML settings or the catalog changed, continue directly to the matching image deployment in the approved window. During this gap Lambda can reject scans because the packaged files differ from the new settings. Enabling a timer can trigger an invocation during this gap. Arrange an approved quiet window first.

## Deploy an existing image or roll back

1. Return to **Application CI and approved release** on **main**. Select `deploy` for the verified image for this commit, or `rollback` for a reviewed earlier image with the same infrastructure settings and catalog.
2. Paste only the verified `sha256:...` into `image_digest`. Omit the repository address, tag, quotes and spaces. Request separate approval in `vc-image-publish` for the Lambda change.
3. The job checks ECR, the scanner's 900-second timeout, image package type and configuration revision. Deployment also checks the commit tag. It updates Lambda code, waits and compares the resulting digest with the approved one.
4. Save the previous and deployed digests from **Summary**. For a rollback across infrastructure revisions, first recover the exact prior private YAML and catalog through a reviewed change and realign Terraform. Verify region, access and recipients before switching. A code rollback alone cannot restore permissions or a schedule.
5. After all jobs finish, return `AWS_RELEASE_ENABLED` to `false`. Log the outcome and next scheduled time. Use the [verification checklist](08_Report_and_Verification.md) for the next authorized run.

## When something looks wrong

| What you see | What to check |
|---|---|
| Green run but nothing changed | Expand the jobs. Look for **Skipped**. Verify manual dispatch on main, exact repository, release variable and selected operation. Deploy and publish are mutually exclusive. |
| Waiting for review | Open the run and check the environment name. Ask its authorized reviewer to inspect the request. |
| Role sign-in failed | Compare the environment, trusted repository subject and account with the [OIDC walkthrough](FIRST-DEPLOYMENT.md#how-github-gets-into-aws). Preserve the existing trust boundary. |
| Digest or revision mismatch | Compare main commit, image summary, YAML bytes, catalog and applied Lambda revision. A later merge changes the expected image tag. Reconcile before retrying. |
| State missing, stale plan or failed apply | Stop. Have the state owner inspect S3 versions, lock holder and actual changes privately. Review a fresh plan after reconciliation. |
| Deployment succeeded, inbox empty | Check whether a scan was due. Inspect the last approved invocation and delivery evidence before requesting another scan. |

Source files: [application.yml](../.github/workflows/application.yml) and [infrastructure.yml](../.github/workflows/infrastructure.yml). GitHub help: [manual runs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) and [reviewing deployments](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/review-deployments).


## Release with Excel attachments and inventory corrections

Publish an image from the reviewed main commit. Review and apply the runtime Terraform plan, then deploy the published digest. Runtime permissions add SES SendRawEmail, Lambda ListLayerVersions and only the global S3 ListMultiRegionAccessPoints API in us-west-2. The catalog change updates INFRA_REVISION. Maintain an approved quiet window between apply and deploy.

Runtime default tags add owner = pradnyakapadne@gmail.com to Terraform-managed POC objects. The separate infra/cicd provider defines the same tag, but the GitHub runtime workflow does not apply that foundation stack. Its owner must run a separate private foundation plan and apply to tag the state bucket and GitHub roles. Preserve the foundation state. Obtain approval for that AWS change.

After release, run only an approved verification scan and confirm both the brief email and the Excel attachment arrive. SES sandbox rules and Gmail sender authentication can still affect delivery or trust warnings.
