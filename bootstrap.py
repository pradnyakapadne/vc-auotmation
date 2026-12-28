"""First installation only. Preflight uses metadata reads and writes a private Markdown report."""

import argparse
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from src.handler import load_config, validate

ROOT = Path(__file__).resolve().parent
REPO = "pradnyakapadne/vc-auotmation"
PREFIX = "custodian-poc"
ENVIRONMENTS = ("vc-image-publish", "vc-terraform-plan", "vc-terraform-apply")
ROLES = ("ci-image-publisher", "ci-tf-plan", "ci-tf-apply", "scanner", "scheduler")
ECR = PREFIX + "/scanner"
STATE = "state/runtime.tfstate"
ECR_TARGETS = (
    "aws_ecr_repository.scanner",
    "aws_ecr_lifecycle_policy.scanner",
    "aws_ecr_repository_policy.scanner",
)
SDK = Config(
    connect_timeout=5,
    read_timeout=12,
    retries={"total_max_attempts": 2},
    ignore_configured_endpoint_urls=True,
)


class Stop(Exception):
    pass


class Pause(Stop):
    """No approval was supplied for this saved plan."""

    def __init__(self, phase, folder):
        super().__init__(f"{phase}: paused before apply.")
        self.phase = phase
        self.folder = folder


class TerraformFailure(Stop):
    """Collect a safe trace, never the full plan, API payload or debug log."""

    def __init__(self, step, exit_code, message):
        self.step = step
        self.exit_code = exit_code
        self.phase = "operator"
        self.trace = []
        self.fix = (
            "Review the failing step privately. Check the provider, account and state before retrying."
        )
        cause = "Terraform returned an unclassified error."
        text = re.sub(r"\x1b\[[0-9;]*m", "", message)
        for pattern, summary, fix in (
            (
                r"AccessDenied|not authorized|Forbidden|\b403\b",
                "AWS denied access.",
                "Check the deployment role and the named AWS action. An access denial does not mean a resource is missing.",
            ),
            (
                r"state lock|ConditionalCheckFailed",
                "Terraform could not lock state.",
                "Confirm other runs have finished. Ask the state owner to inspect the lock. Never remove it blindly.",
            ),
            (
                r"expiredtoken|SSO session|refresh cached credentials|InvalidClientTokenId",
                "AWS session expired or invalid.",
                "Run aws sso login --profile YOUR_PROFILE, then verify the caller account.",
            ),
            (
                r"invalid backend configuration argument|unsupported argument",
                "Unsupported Terraform option.",
                "Check the pinned Terraform version and backend options. Keep the S3 ownership checks intact.",
            ),
            (
                r"no state file was found|NoSuchKey|NoSuchBucket|state snapshot",
                "Terraform could not locate the expected state.",
                "Verify account, region, bucket and key. Recover the original state; do not start a new stack over existing resources.",
            ),
            (
                r"InvalidParameterValueException|image .*not found|ImageNotFound",
                "Invalid resource input or missing image.",
                "Verify the approved image digest, region and resource arguments in the saved plan.",
            ),
            (
                r"lock file|checksum|provider packages|provider registry|plugin cache",
                "Provider installation or version check failed.",
                "Check the pinned Terraform version, lockfile, registry access and provider cache. Keep the reviewed lockfile.",
            ),
            (
                r"already exists|EntityAlreadyExists|BucketAlreadyOwnedByYou",
                "An AWS name is already in use.",
                "Confirm ownership and restore the correct Terraform records before proceeding.",
            ),
            (
                r"timeout|timed out|no such host|connection refused|x509",
                "Connectivity or certificate check failed.",
                "Check DNS, VPN, proxy and certificates. Confirm AWS state if an apply was interrupted.",
            ),
        ):
            if re.search(pattern, text, re.I):
                cause, self.fix = summary, fix
                break
        for pattern in (
            r'backend configuration argument "([a-z_0-9]+)"',
            r"\bwith ((?:module\.[a-z0-9_]+\.)*(?:data\.)?aws_[a-z0-9_]+\.[a-z0-9_]+)",
            r"\bon (?:[^ \n]+[/\\])?([a-zA-Z0-9_-]+\.tf line \d+)",
            r"(?:perform: |action: )([a-z0-9-]+:[A-Za-z0-9]+)\b",
            r"\b(AccessDeniedException|AccessDenied|ExpiredToken|InvalidClientTokenId|NoSuchBucket|NoSuchKey|EntityAlreadyExists|UnauthorizedOperation|InvalidParameterValueException|ThrottlingException)\b",
        ):
            for value in re.findall(pattern, text):
                if (
                    len(self.trace) < 6
                    and len(value) < 96
                    and value not in self.trace
                    and not re.search(r"\d{12}", value)
                ):
                    self.trace.append(value)
        if "unclassified" in cause:
            self.fix = {
                "init": "Check the backend arguments, region and provider lock file, then verify access to the state bucket.",
                "state": "Check the expected state key, operator permissions and the last successful apply. Do not create replacement state.",
                "validate": "Check the resource and source line below in the reviewed checkout. Run terraform validate in the private working folder.",
                "plan": "Inspect provider access, required inputs and existing infrastructure. Resolve discrepancies before requesting a new plan.",
                "apply": "Stop. Reconcile the exact saved plan, partial resources and Terraform state before requesting another change.",
                "show": "Confirm the saved plan belongs to this folder, CLI version and provider lockfile.",
            }.get(step, self.fix)
        if step == "init" and self.trace and "Unsupported" in cause:
            cause += " Check " + self.trace[0] + "."
        super().__init__(f"terraform {step} failed (exit {exit_code}). {cause}")


def remedy(label, detail):
    info = f"{label} {detail}".lower()
    if "wrong origin" in info or "working tree" in info or "checkout" in info:
        return "Check git status and git remote get-url origin. Keep private files ignored and synchronize the reviewed client main branch."
    if "paused before apply" in info or "confirmation declined" in info:
        return "Review the approved scope. Only enter the exact phrase displayed if the stage has approval."
    if "lookup-" in info or "timedout" in info or "endpointconnection" in info:
        return "Check VPN, proxy, endpoint access and the selected home region. Retry the read-only check."
    if "terraform" in info and "timed out" in info:
        return "Check account connectivity and state before restarting a timed-out operation."
    if "operator interrupted" in info or "keyboardinterrupt" in info:
        return (
            "Check which phase completed and reconcile any partial apply with the client before resuming."
        )
    if (
        "tokenretrieval" in info
        or "expiredtoken" in info
        or "ssotoken" in info
        or "unauthorizedsso" in info
    ):
        return "Run aws sso login --profile YOUR_PROFILE. Verify the account with aws sts get-caller-identity --profile YOUR_PROFILE. Retry from this checkout."
    if "profilenotfound" in info or "nocredentials" in info:
        return "Run aws configure list-profiles. Use the exact approved name and renew its SSO session."
    if "account mismatch" in info or "account boundary" in info:
        return "Stop. Confirm all 12 digits with the client and compare the SSO profile, YAML and AWS_ACCOUNT_ID."
    if "accessdenied" in info or "unauthorizedoperation" in info or "forbiddenexception" in info:
        return "Ask the client to verify the listed API permission. Retry discovery with an approved read fallback only."
    if "github access" in info or "github http" in info:
        return "Check gh auth status and access to main. For HTTP 403 or 404 confirm repository permissions, required environments and secret metadata visibility."
    if "secret" in info or label in ("CLIENT_CONFIG_YAML", "AWS_ACCOUNT_ID", "BOOTSTRAP_IMAGE_URI"):
        return "Check repository Actions secrets and CLI metadata permissions. Set only missing names. The image URI is available after publish."
    if "github" in info or label in ENVIRONMENTS or label == "AWS_RELEASE_ENABLED":
        return "Run gh auth status. Check the repository, main, required reviewers, environment names and Actions settings in the deployment guide."
    if "terraform state" in info or "terraform.tfstate" in info:
        return "Check bucket access, expected state key and the last completed stage. Preserve the S3 and local records."
    if "locked" in info or "state" in info or "existing" in info or "workspace" in info:
        return "Keep the .bootstrap directory. Reconcile the saved state, bucket, account and active operator with the client. Do not delete resources or force-unlock."
    if "image" in info or "digest" in info:
        return "Compare the publish summary, current main revision and exact private YAML bytes with ECR. Use the approved digest."
    if "terraform" in info:
        return "Check the pinned CLI version and the private plan. Have the operator investigate before retrying."
    if "yaml" in info or "config" in info:
        return "Check indentation, field types and the quoted account against config.yaml. Keep scheduling and auto-tagging disabled."
    if "not authorized" in info or "accessdenied" in info or "unauthorized" in info:
        return "Confirm the specific account, service permission and approved operator profile. Do not grant administrator access just to clear this check."
    if "offline" in info:
        return "Run authenticated preflight with the private YAML and an approved profile."
    return (
        "Follow the evidence above. Verify the named prerequisite with the client, then repeat preflight."
    )


def blockers(rows, failure=None):
    lines = ["## Blockers", ""]
    for section, label, status, detail in rows:
        if status not in ("BLOCK", "UNKNOWN"):
            continue
        lines += [f"### {section} / {label} ({status})", "", f"**What happened:** {detail}", ""]
        if isinstance(failure, TerraformFailure) and section == "Operator action":
            lines.extend(
                [
                    "**Terraform diagnostic** (filtered)",
                    "",
                    "~~~text",
                    f"{failure.phase} -> terraform {failure.step} -> exit {failure.exit_code}",
                    *failure.trace,
                    "~~~",
                    "",
                    "**How to fix:** " + failure.fix,
                    "",
                ]
            )
            if failure.step == "apply":
                lines.extend(
                    ["An apply can leave resources behind. Check state and AWS before any retry.", ""]
                )
        else:
            lines.extend(["**How to fix:** " + remedy(label, detail), ""])
    if len(lines) == 2:
        lines += ["No blocking checks recorded. Review any REVIEW items before proceeding.", ""]
    return lines


def trace(message):
    if args.debug:
        print("[debug]", message, file=sys.stderr)


def code(exc):
    if isinstance(exc, ClientError):
        return exc.response["Error"]["Code"]
    return type(exc).__name__


def command(argv, cwd=ROOT, env=None, timeout=90, *, allow_empty_state=False):
    trace("Running " + Path(argv[0]).name + " " + argv[1].split("/")[0])
    try:
        result = subprocess.run(
            argv, cwd=cwd, capture_output=True, stdin=subprocess.DEVNULL, timeout=timeout, env=env
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        if argv[0] == "terraform" and isinstance(exc, subprocess.TimeoutExpired):
            raise TerraformFailure(argv[1], "timeout", "Timed out") from None
        raise Stop(f"{argv[0]} unavailable or timed out ({code(exc)})") from None
    if result.returncode:
        # Never expose raw private settings, plan JSON or session details.
        message = result.stderr.decode(errors="replace")
        if (
            allow_empty_state
            and result.returncode == 1
            and message.strip().startswith("No state file was found!")
        ):
            return ""
        if argv[0] == "terraform":
            # Some providers emit diagnostics to stdout. Exclude show JSON, which can include private values.
            if argv[1] in ("init", "validate", "plan", "apply", "state"):
                message += "\n" + result.stdout.decode(errors="replace")
            raise TerraformFailure(argv[1], result.returncode, message)
        status = re.search(r"HTTP (\d{3})", message)
        if status:
            raise Stop(f"GitHub HTTP {status[1]}") from None
        raise Stop(f"{argv[0]} {argv[1]} failed (exit {result.returncode})")
    return result.stdout.decode("utf-8", errors="replace").strip()


def github(path, query):
    # Use GET and project only the required metadata before it reaches our process.
    output = command(
        [
            "gh",
            "api",
            "--hostname",
            "github.com",
            "--method",
            "GET",
            "repos/" + REPO + path,
            "--jq",
            "{result: (" + query + ")}",
        ]
    )
    return json.loads(output)["result"]


class Preflight:
    def __init__(self, config):
        self.config = config
        self.account = config["aws"]["account_id"]
        self.region = config["aws"]["home_region"]
        self.bucket = f"{PREFIX}-{self.account}-{self.region}-cicd-state"
        self.rows = []
        self.sessions = {}
        self.creating_oidc = False
        self.subject = ""
        self.sha = ""
        self.revision = hashlib.sha256(
            args.config.read_bytes() + (ROOT / "policies.yml").read_bytes()
        ).hexdigest()
        self.image = None

    def record(self, section, check, status, detail):
        self.rows.append((section, check, status, detail))
        trace(f"{section} / {check} / {status}")

    def session(self, profile):
        if profile not in self.sessions:
            session = boto3.Session(profile_name=profile, region_name=self.region)
            identity = session.client("sts", config=SDK).get_caller_identity()
            if identity["Account"] != self.account:
                raise Stop("Account mismatch. Check the named AWS profile and private YAML.")
            self.sessions[profile] = session
        return self.sessions[profile]

    def check(self, section, label, service, method, describe, *, absent=None, **params):
        for n, profile in enumerate(dict.fromkeys([args.profile, *args.fallback_profile])):
            if not profile:
                raise Stop("Supply --profile for AWS checks.")
            try:
                client = self.session(profile).client(service, config=SDK)
                response = getattr(client, method)(**params)
                status, detail = describe(response)
                self.record(section, label, status, detail + f" (profile {n + 1})")
                return response
            except ClientError as ex:
                reason = code(ex)
                if absent and reason in (
                    "NoSuchEntity",
                    "NotFoundException",
                    "RepositoryNotFoundException",
                    "ResourceNotFoundException",
                    "404",
                    "NoSuchBucket",
                    "NoSuchKey",
                    "NoSuchTagSet",
                    "NoSuchBucketPolicy",
                ):
                    self.record(section, label, *absent)
                    return False
                if reason in (
                    "AccessDenied",
                    "AccessDeniedException",
                    "403",
                    "UnauthorizedOperation",
                    "ForbiddenException",
                ) and n < len(args.fallback_profile):
                    trace(f"{label} denied on profile {n + 1}, checking fallback")
                    continue
                break
            except Stop:
                raise
            except Exception as ex:
                reason = code(ex)
                break
        self.record(section, label, "UNKNOWN", f"{reason}. Check {service}.{method} access.")
        return None

    def git_checks(self):
        section = "GitHub and release gates"
        try:
            name = command(["git", "remote", "get-url", "origin"])
            if name.removesuffix(".git").lower() not in (
                "https://github.com/" + REPO.lower(),
                "git@github.com:" + REPO.lower(),
            ):
                raise Stop("Wrong origin. Check the client repository.")
            self.sha = command(["git", "rev-parse", "HEAD"])
            if command(["git", "status", "--porcelain", "--untracked-files=normal"]):
                raise Stop("Working tree differs from the reviewed revision.")
            if ROOT in args.config.parents and command(
                ["git", "ls-files", "--", str(args.config.relative_to(ROOT))]
            ):
                raise Stop("Client configuration must stay outside source control.")
            if command(["git", "branch", "--show-current"]) != "main":
                raise Stop("Use the main branch.")
            self.record(section, "Client checkout", "PASS", f"Clean main at {self.sha[:12]}")
        except Stop as exc:
            self.record(section, "Client checkout", "BLOCK", str(exc))
        try:
            repo = github(
                "", "{id,owner_id:.owner.id,full_name,private,default_branch,admin:.permissions.admin}"
            )
            if repo["full_name"] != REPO or repo["default_branch"] != "main":
                raise Stop("Check the GitHub repository name or default branch.")
            self.record(
                section,
                "Repository",
                "PASS" if repo["private"] else "REVIEW",
                "Private" if repo["private"] else "Public. Review access and keep client data private.",
            )
            remote = github("/commits/main", ".sha")
            self.record(
                section,
                "Remote revision",
                "PASS" if self.sha == remote else "BLOCK",
                "Local revision matches GitHub main."
                if self.sha == remote
                else "Synchronize the reviewed main revision.",
            )
            owner, name = REPO.split("/")
            self.subject = f"{owner}@{repo['owner_id']}/{name}@{repo['id']}"
            if args.legacy_subject:
                self.subject = REPO
            self.record(
                section,
                "IAM trust subject",
                "REVIEW",
                f"Verify repo:{self.subject}:environment:<name> against the GitHub OIDC settings.",
            )
        except (Stop, KeyError, ValueError, TypeError):
            self.record(
                section, "GitHub access", "UNKNOWN", "Sign in with gh auth login and check access to main."
            )
        try:
            secrets = github(
                "/actions/secrets?per_page=100", "{names:[.secrets[].name],count:.total_count}"
            )
            for key in ("AWS_ACCOUNT_ID", "CLIENT_CONFIG_YAML", "BOOTSTRAP_IMAGE_URI"):
                if key in secrets["names"]:
                    self.record(section, key, "PASS", "Present. GitHub hides its value.")
                elif secrets["count"] > len(secrets["names"]):
                    self.record(
                        section, key, "UNKNOWN", "Secret list incomplete. Check repository settings."
                    )
                elif key == "BOOTSTRAP_IMAGE_URI" and args.operation != "finish":
                    self.record(section, key, "LATER", "Set the full digest URI after image publication.")
                else:
                    self.record(section, key, "BLOCK", "Missing repository secret.")
        except Stop as exc:
            self.record(
                section,
                "AWS_ACCOUNT_ID, CLIENT_CONFIG_YAML, BOOTSTRAP_IMAGE_URI",
                "UNKNOWN",
                f"{exc}. Check repository secret metadata access.",
            )
        try:
            value = github("/actions/variables/AWS_RELEASE_ENABLED", ".value")
            if value not in ("true", "false"):
                raise Stop("Use lowercase true or false.")
            self.record(
                section,
                "AWS_RELEASE_ENABLED",
                "PASS" if value == "true" else "LATER",
                f"{value}. Enable only for approved releases.",
            )
        except Stop as exc:
            self.record(
                section,
                "AWS_RELEASE_ENABLED",
                "UNKNOWN" if "404" not in str(exc) else "BLOCK",
                f"{exc}. Confirm variable access and define it initially as false.",
            )
        for env in ENVIRONMENTS:
            try:
                info = github(
                    "/environments/" + env,
                    "{rules:[.protection_rules[].type],branches:.deployment_branch_policy}",
                )
                protected = "required_reviewers" in info["rules"] and bool(info["branches"])
                self.record(
                    section,
                    env,
                    "PASS" if protected else "BLOCK",
                    "Confirm main branch and reviewer membership."
                    if protected
                    else "Configure reviewers and branch protection.",
                )
            except Stop as exc:
                self.record(
                    section,
                    env,
                    "BLOCK" if "404" in str(exc) else "UNKNOWN",
                    f"{exc}. Check that this environment exists and is accessible.",
                )
        try:
            enabled = github("/actions/permissions", ".enabled")
            self.record(
                section,
                "GitHub Actions",
                "PASS" if enabled else "BLOCK",
                "Enabled" if enabled else "Disabled",
            )
        except Stop as exc:
            self.record(section, "GitHub Actions", "UNKNOWN", str(exc))

    def sso_status(self, response):
        # STS exposes the caller ARN but no CloudTrail session issuer. Check only format and domain.
        parts = response["Arn"].split("/")
        if len(parts) != 3 or not parts[1].startswith("AWSReservedSSO_"):
            return "REVIEW", "Alternate identity. No automatic owner attribution."
        username = parts[-1]
        domains = self.config["ownership"]["allowed_email_domains"]
        matches = "@" + username.split("@")[-1].lower() in domains and re.fullmatch(
            r"[A-Za-z0-9_+=-]+(?:[.][A-Za-z0-9_+=-]+)*@[A-Za-z0-9.-]+", username
        )
        return (
            "PASS" if matches else "REVIEW",
            "SSO session name matches the domain filter."
            if matches
            else "Review the SSO session format or domain.",
        )

    def aws_checks(self):
        session = self.session(args.profile)
        self.record(
            "AWS", "Account boundary", "PASS", f"Account ending {self.account[-4:]} in {self.region}"
        )
        regions = set(self.config["aws"]["regions"]) | {self.region}
        self.check(
            "AWS",
            "Approved region availability",
            "ec2",
            "describe_regions",
            lambda r: (
                "PASS" if {x["RegionName"] for x in r["Regions"]} == regions else "BLOCK",
                ", ".join(sorted(x["RegionName"] for x in r["Regions"])),
            ),
            RegionNames=sorted(regions),
        )
        ses = self.check(
            "Email",
            "SES account",
            "sesv2",
            "get_account",
            lambda r: (
                "PASS"
                if r["SendingEnabled"]
                and r["EnforcementStatus"] == "HEALTHY"
                and r["SendQuota"]["Max24HourSend"] >= len(self.config["report"]["recipients"])
                else "BLOCK",
                f"Sending {r['SendingEnabled']}, production {r['ProductionAccessEnabled']}, "
                f"{r['EnforcementStatus']}, daily quota {r['SendQuota']['Max24HourSend']}, "
                f"rate {r['SendQuota']['MaxSendRate']}/second",
            ),
        )
        report = self.config["report"]
        for idx, address in enumerate(dict.fromkeys([report["sender"], *report["recipients"]])):
            if idx and ses and ses["ProductionAccessEnabled"]:
                continue
            domain = address.split("@")[-1]
            label = "Sender" if not idx else f"Recipient {idx}"
            for identity in (address, domain):
                try:
                    result = session.client("sesv2", config=SDK).get_email_identity(EmailIdentity=identity)
                    if result.get("VerifiedForSendingStatus"):
                        self.record("Email", label, "PASS", "Verified address or domain.")
                        break
                except ClientError as exc:
                    if code(exc) != "NotFoundException":
                        self.check(
                            "Email",
                            label,
                            "sesv2",
                            "get_email_identity",
                            lambda r: (
                                "PASS" if r.get("VerifiedForSendingStatus") else "BLOCK",
                                "Check verification.",
                            ),
                            EmailIdentity=identity,
                        )
                        break
            else:
                self.record("Email", label, "BLOCK", "Verify the address or its domain in the home region.")
        self.check(
            "Capacity",
            "Lambda concurrency",
            "lambda",
            "get_account_settings",
            lambda r: (
                "PASS" if r["AccountLimit"]["UnreservedConcurrentExecutions"] else "BLOCK",
                "Regional limit {ConcurrentExecutions}, unreserved {UnreservedConcurrentExecutions}".format(
                    **r["AccountLimit"]
                ),
            ),
        )
        provider = self.check(
            "Access",
            "GitHub OIDC",
            "iam",
            "get_open_id_connect_provider",
            lambda r: (
                "PASS" if "sts.amazonaws.com" in r["ClientIDList"] else "BLOCK",
                "Existing provider. Check for the STS audience.",
            ),
            absent=(
                "NEW" if args.create_oidc_provider else "BLOCK",
                "Absent. Creation needs --create-oidc-provider and approval.",
            ),
            OpenIDConnectProviderArn=f"arn:aws:iam::{self.account}:oidc-provider/token.actions.githubusercontent.com",
        )
        self.creating_oidc = provider is False
        self.check("Access", "SSO session", "sts", "get_caller_identity", self.sso_status)
        for role in ROLES:
            self.check(
                "Existing",
                role,
                "iam",
                "get_role",
                lambda r: ("FOUND", "Existing IAM role."),
                absent=("NEW", "Role absent."),
                RoleName=PREFIX + "-" + role,
            )
        fn = PREFIX + "-scanner"
        self.check(
            "Existing",
            "State bucket",
            "s3",
            "head_bucket",
            lambda r: ("FOUND", "State bucket exists."),
            absent=("NEW", "Bucket absent."),
            Bucket=self.bucket,
            ExpectedBucketOwner=self.account,
        )
        self.check(
            "Existing",
            "ECR scanner",
            "ecr",
            "describe_repositories",
            lambda r: (
                "FOUND" if r["repositories"][0]["imageTagMutability"] == "IMMUTABLE" else "BLOCK",
                "Repository exists. Verify Terraform ownership.",
            ),
            absent=("NEW", "Repository absent."),
            repositoryNames=[ECR],
        )
        self.check(
            "Existing",
            "Lambda scanner",
            "lambda",
            "get_function_configuration",
            lambda r: ("FOUND", f"State {r['State']}, timeout {r['Timeout']}s, package {r['PackageType']}"),
            absent=("NEW", "Function absent."),
            FunctionName=fn,
        )
        self.check(
            "Existing",
            "Scanner logs",
            "logs",
            "describe_log_groups",
            lambda r: (
                "FOUND" if any(x["logGroupName"] == "/aws/lambda/" + fn for x in r["logGroups"]) else "NEW",
                "Checked the exact log group.",
            ),
            logGroupNamePrefix="/aws/lambda/" + fn,
        )
        self.check(
            "Existing",
            "Scheduler group",
            "scheduler",
            "get_schedule_group",
            lambda r: ("FOUND", r["State"]),
            absent=("NEW", "Group absent."),
            Name=PREFIX,
        )
        for group in (PREFIX, "default"):
            self.check(
                "Existing",
                f"Daily schedule in {group}",
                "scheduler",
                "get_schedule",
                lambda r: ("BLOCK" if r["State"] == "ENABLED" else "FOUND", r["State"]),
                absent=("NEW", "Schedule absent."),
                GroupName=group,
                Name=PREFIX + "-eod",
            )
        self.check(
            "Existing",
            "Other project schedules",
            "scheduler",
            "list_schedules",
            lambda r: (
                "BLOCK" if r["Schedules"] else "PASS",
                f"{len(r['Schedules'])} matching schedule(s).",
            ),
            NamePrefix=PREFIX,
        )
        for event in ("CreateBucket", "CreateVolume", "RunInstances"):
            self.check(
                "Evidence",
                event,
                "cloudtrail",
                "lookup_events",
                lambda r: (
                    "PASS",
                    "Sample found." if r["Events"] else "Lookup permitted, no creation sample.",
                ),
                LookupAttributes=[{"AttributeKey": "EventName", "AttributeValue": event}],
                MaxResults=1,
            )
        self.inventory()

    def inventory(self):
        # Bounded preflight only. Do not call scanner policies or enumerate foreign buckets.
        scope = "Mumbai inventory sample"
        selected = self.config["services"]
        for group, service, method, key, options in (
            (
                "EC2",
                "ec2",
                "describe_instances",
                "Reservations",
                dict(
                    MaxResults=100,
                    Filters=[
                        dict(
                            Name="instance-state-name",
                            Values=["pending", "running", "stopped", "stopping", "shutting-down"],
                        )
                    ],
                ),
            ),
            ("EBS", "ec2", "describe_volumes", "Volumes", dict(MaxResults=100)),
            ("EIP", "ec2", "describe_addresses", "Addresses", {}),
            ("EKS", "eks", "list_clusters", "clusters", dict(maxResults=100)),
            ("ECS", "ecs", "list_clusters", "clusterArns", dict(maxResults=100)),
            ("S3", "s3", "list_buckets", "Buckets", dict(BucketRegion=self.region, MaxBuckets=100)),
            ("RDS", "rds", "describe_db_instances", "DBInstances", dict(MaxRecords=100)),
            ("DynamoDB", "dynamodb", "list_tables", "TableNames", dict(Limit=100)),
            ("ELB", "elb", "describe_load_balancers", "LoadBalancerDescriptions", dict(PageSize=100)),
            ("ELB", "elbv2", "describe_load_balancers", "LoadBalancers", dict(PageSize=100)),
        ):
            if group not in selected:
                continue

            def count(page, key=key, group=group):
                size = sum(len(r["Instances"]) for r in page[key]) if group == "EC2" else len(page[key])
                more = any(
                    page.get(k)
                    for k in (
                        "NextToken",
                        "nextToken",
                        "NextMarker",
                        "ContinuationToken",
                        "LastEvaluatedTableName",
                        "Marker",
                    )
                )
                return (
                    "REVIEW" if more else "PASS",
                    f"{size} observed" + (" (first page only)" if more else ""),
                )

            page = self.check(scope, service + "." + method, service, method, count, **options)
            if group != "S3" or not page:
                continue
            for bucket in page["Buckets"][:1]:
                if bucket.get("BucketRegion") != self.region:
                    self.record(scope, "Tag access", "UNKNOWN", "Bucket region unavailable.")
                    break
                self.check(
                    scope,
                    "Sample bucket tag read",
                    "s3",
                    "get_bucket_tagging",
                    lambda r: (
                        "PASS",
                        "Owner present."
                        if any(
                            t["Key"] == self.config["ownership"]["tag_key"] and t["Value"].strip()
                            for t in r["TagSet"]
                        )
                        else "Owner missing or empty. Review only.",
                    ),
                    absent=("PASS", "No tag set was returned. Review ownership."),
                    Bucket=bucket["Name"],
                    ExpectedBucketOwner=self.account,
                )
            self.check(
                scope,
                "Tag discovery",
                "resourcegroupstaggingapi",
                "get_resources",
                lambda r: ("PASS", "Tag listing permitted."),
                ResourceTypeFilters=["s3:bucket"],
                ResourcesPerPage=1,
            )

    def evaluate(self):
        self.record(
            "Configuration",
            "Account and region",
            "PASS",
            f"Account ending {self.account[-4:]}, {self.region}. Schedule off, report only.",
        )
        self.record(
            "Configuration",
            "Coverage",
            "PASS",
            f"{len(self.config['services'])} groups, {len(validate(args.config))} validated resource definitions.",
        )
        try:
            installed = json.loads(command(["terraform", "version", "-json"]))["terraform_version"]
            self.record("Tools", "Terraform", "PASS" if installed == "1.15.6" else "BLOCK", installed)
        except (Stop, ValueError, KeyError):
            self.record("Tools", "Terraform", "BLOCK", "Install the exact pinned Terraform version.")
        if not args.offline:
            raw = args.config.read_bytes()
            normalized = raw.decode("utf-8-sig").replace(chr(13) + chr(10), chr(10)).rstrip(chr(10)) + chr(
                10
            )
            if raw != normalized.encode("utf-8"):
                self.record(
                    "Configuration",
                    "File format",
                    "BLOCK",
                    "Save UTF-8 without BOM, LF endings and one final newline.",
                )
        if args.offline:
            self.record(
                "AWS and GitHub",
                "Network checks",
                "UNKNOWN",
                "Offline mode. Re-run an authenticated preflight.",
            )
            return
        self.git_checks()
        self.aws_checks()

    def next_command(self):
        present = {key for section, key, flag, _ in self.rows if section == "Existing" and flag == "FOUND"}
        if any(row[2] in ("BLOCK", "UNKNOWN") for row in self.rows):
            operation = "preflight"
            advice = "Resolve blockers and check permissions, then repeat preflight."
        elif any(
            row[0] == "Existing" and row[1] == "Lambda scanner" and row[2] == "FOUND" for row in self.rows
        ):
            return (
                "Lambda already exists. Verify state and review docs/06_Operations_Guide.md. Skip first-install commands.",
                "",
            )
        elif present.intersection({"Scanner logs", "Scheduler group", "scanner", "scheduler"}):
            return "Review the partial installation and state with the client before proceeding.", ""
        elif not any(
            row[0] == "Existing"
            and row[2] == "NEW"
            and row[1] in ("State bucket", "ECR scanner", *ROLES[:3])
            for row in self.rows
        ):
            operation = "finish"
            advice = "Publish the reviewed image, set BOOTSTRAP_IMAGE_URI, then review the runtime plan."
        else:
            operation = "deploy"
            advice = "Verify OIDC and client settings, then review the foundation and repository plans separately."
        if args.offline:
            return (
                "Offline only. Prepare the private YAML and an authorized profile.",
                "python bootstrap.py preflight --profile YOUR_PROFILE",
            )
        flags = ["python", "bootstrap.py", operation, "--config", str(args.config)]
        profile = args.profile if operation == "preflight" else args.deployment_profile or args.profile
        if profile:
            flags += ["--profile", profile]
        if operation == "preflight":
            for fallback in args.fallback_profile:
                flags.extend(["--fallback-profile", fallback])
            if args.deployment_profile:
                flags.extend(["--deployment-profile", args.deployment_profile])
        if args.legacy_subject:
            flags.append("--legacy-subject")
        if args.create_oidc_provider:
            flags.append("--create-oidc-provider")
        if operation == "finish":
            flags.extend(["--digest", args.digest or "sha256:REPLACE_WITH_VERIFIED_DIGEST"])
        command_line = (
            " ".join(
                "'" + token.replace("'", "''") + "'"
                if not re.fullmatch(r"[A-Za-z0-9_./:-]+", token)
                else token
                for token in flags
            )
            if os.name == "nt"
            else shlex.join(flags)
        )
        return advice, command_line

    def save(self, failure=None, completed=None):
        advice, cmd = self.next_command()
        issues = [f"{field} ({state})" for _, field, state, _ in self.rows if state in ("BLOCK", "UNKNOWN")]
        message = "Hold for review" if issues else "Ready for operator review"
        if not issues and not cmd:
            message = "Existing installation: verify state"
        if isinstance(failure, Pause):
            message = "Plan ready for review" if args.plan_only else "Approval paused"
            advice = (
                f"Review the {failure.phase} plan. No changes were applied for this stage. "
                "Earlier approved stages remain in place. Repeat the command after approval to review a fresh plan."
            )
        elif failure:
            advice = "Read Blockers below. Resolve the cause before repeating preflight."
        elif completed:
            message = "Initial ECR setup complete" if completed == "deploy" else "Runtime installed"
            advice = (
                "Approve publication separately. Run application.yml on main with operation publish, "
                "set BOOTSTRAP_IMAGE_URI, then rerun preflight."
                if completed == "deploy"
                else "Review the deployed resources and obtain approval before invocation. Scheduling remains off."
            )
            cmd = ""
        lines = [
            "# AWS ownership | First deployment preflight",
            "",
            "**" + message + "**",
            "",
            f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC} | Account ending {self.account[-4:]} | {self.region}",
            "",
            "## Next step",
            "",
            advice,
            "",
        ]
        if cmd:
            lines.extend(["~~~" + ("powershell" if os.name == "nt" else "bash"), cmd, "~~~", ""])
        if isinstance(failure, Pause):
            lines += [
                "## Inspect your plan",
                "",
                "Run this locally. Keep the output private.",
                "",
                "~~~powershell",
                f'terraform -chdir="{failure.folder}" show bootstrap.tfplan',
                "~~~",
                "",
            ]
        lines.extend(blockers(self.rows, failure))
        if isinstance(failure, TerraformFailure):
            lines.extend(
                [
                    "## Recovery",
                    "",
                    "Keep .bootstrap intact. Resource discovery above was recorded before deployment. "
                    "Earlier approved stages may have completed. A failed init or plan does not apply the failed stage.",
                    "",
                    "Open [the troubleshooting guide](FIRST-DEPLOYMENT.md#troubleshooting) in the client checkout.",
                    "",
                ]
            )
        if any(state == "REVIEW" for _, _, state, _ in self.rows):
            lines.extend(["## Operator review", ""])
            lines.extend(
                f"- **{name}**: {detail}" for _, name, state, detail in self.rows if state == "REVIEW"
            )
            lines.append("")
        lines.extend(
            [
                "**NEW** means available for creation. **FOUND** requires a Terraform ownership check. "
                "**UNKNOWN** means the check was inconclusive. **LATER** identifies a later release step. "
                "**REVIEW** requires the operator to check the reported assumption.",
                "",
            ]
        )
        previous = ""
        for section, label, status, detail in self.rows:
            if section != previous:
                lines.extend(
                    ["", "## " + section, "", "| Check | Result | Evidence or action |", "|---|---|---|"]
                )
                previous = section
            table_detail = detail.replace("|", " / ").replace("\n", " ")
            lines.append(f"| {label} | **{status}** | {table_detail} |")
        lines += [
            "",
            "## Scope and cost",
            "",
            "Read-only preflight. No Lambda invocation, email, schedule or tag changes. "
            "The sample covers selected primary types in Mumbai only. Both load balancer APIs are counted separately. "
            "Region availability is distinct from inventory access. The scanner role, duration, email delivery, "
            "GitHub trust and private secret values still require approved verification.",
            "",
            "Five-day estimate for the foundation and empty ECR repository: under USD 0.01 for light state usage. "
            "For five daily 1 GB runs of 1–15 minutes with one recipient, 1–2 GB of images and light logs, "
            "budget roughly USD 0.02–0.12. Excludes CI runner charges, retries, other workloads and taxes.",
            "",
            "Schedule and tag writes start disabled. OIDC subjects must match the chosen GitHub environments exactly.",
        ]
        if self.image:
            lines.extend(
                [
                    "",
                    "## Image verified in ECR",
                    "",
                    "Set BOOTSTRAP_IMAGE_URI to this private release reference.",
                    "",
                    "~~~text",
                    self.image,
                    "~~~",
                ]
            )
        write_report(lines)
        print(message, "|", args.report)
        if issues:
            print("Blockers:", "; ".join(issues))
            if isinstance(failure, TerraformFailure):
                print("Recovery:", failure.fix)
        if cmd:
            print(advice, "\n" + cmd)
        return not issues


def write_report(lines):
    args.report.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.report.with_suffix(".md.tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as file:
        file.write("\n".join(lines) + "\n")
    tmp.replace(args.report)


def terraform(folder, env, phase, *flags):
    """Approve the exact saved plan and refuse unreviewed changes or deletes."""

    def run_tf(*params):
        # The first S3 state is written by the ECR apply. The caller has already
        # checked the bucket owner, region, missing runtime state and absence of a lock.
        return command(
            ["terraform", *params],
            cwd=folder,
            env=env,
            timeout=1200,
            allow_empty_state=phase == "repository" and params == ("state", "list", "-no-color"),
        )

    def tf(*params):
        try:
            return run_tf(*params)
        except TerraformFailure as exc:
            exc.phase = phase
            raise
        except Stop as exc:
            raise Stop(f"{phase} / terraform {params[0]}: {exc}") from None

    tf("init", "-input=false", "-lockfile=readonly", *flags)
    tf("validate", "-no-color")
    state = (
        set(tf("state", "list", "-no-color").splitlines())
        if phase != "foundation" or (folder / "terraform.tfstate").exists()
        else set()
    )
    if phase == "repository" and state - set(ECR_TARGETS):
        raise Stop("Existing scanner state. First-deployment targeting is disabled.")
    if phase == "runtime" and state != set(ECR_TARGETS):
        raise Stop("Expected only the three reviewed ECR entries in the runtime state.")
    plan = folder / "bootstrap.tfplan"
    targets = ["-target=" + item for item in ECR_TARGETS] if phase == "repository" else []
    tf("plan", "-no-color", "-input=false", "-lock-timeout=60s", *targets, "-out=" + str(plan))
    review = json.loads(tf("show", "-json", str(plan)))
    changed = [
        change
        for change in review.get("resource_changes", [])
        if change["mode"] == "managed" and change["change"]["actions"] != ["no-op"]
    ]
    if (
        review.get("errored")
        or review.get("deferred_changes")
        or any(res["change"]["actions"] != ["create"] or res.get("previous_address") for res in changed)
    ):
        raise Stop(f"{phase}: existing infrastructure would change. Review the private plan manually.")
    if phase == "repository" and any(res["address"] not in ECR_TARGETS for res in changed):
        raise Stop("Unexpected resource outside the initial repository.")
    if phase == "runtime":
        if any(res["address"] in ECR_TARGETS for res in changed):
            raise Stop("Unexpected repository changes during scanner installation.")
        checks = {res["address"]: res["change"]["after"] for res in changed}
        if checks.get("aws_scheduler_schedule.eod", {}).get("state") != "DISABLED":
            raise Stop("Runtime plan must create a disabled schedule.")
        if checks.get("aws_lambda_function.scanner", {}).get("image_uri") != env["TF_VAR_image_uri"]:
            raise Stop("Runtime plan image mismatch.")
    if phase == "repository" and set(state).union(res["address"] for res in changed) != set(ECR_TARGETS):
        raise Stop("The reviewed first plan must cover all three ECR resources.")
    if not changed:
        print(f"{phase}: no changes.")
        return
    print(f"\n{phase} | region {env['AWS_REGION']} | {len(changed)} additions only")
    for res in changed:
        print("  +", res["address"])
    print(f'Inspect privately: terraform -chdir="{folder}" show bootstrap.tfplan')
    print(
        "Cost over five days: under USD 0.01 for initial idle infrastructure. No image publication or scan."
    )
    print(
        {
            "foundation": "Private state and GitHub roles for image publication, plan and reviewed apply.",
            "repository": "Immutable image repository, lifecycle and Lambda read policy.",
            "runtime": "Report-only scanner, logging, SES permissions and disabled scheduling.",
        }[phase]
    )
    fingerprint = hashlib.sha256(plan.read_bytes()).hexdigest()
    phrase = f"APPLY {phase} {env['TF_VAR_account_id']}"
    if (
        args.plan_only
        or not sys.stdin.isatty()
        or input(f"After approval type {phrase} to apply: ") != phrase
    ):
        raise Pause(phase, folder)
    if hashlib.sha256(plan.read_bytes()).hexdigest() != fingerprint:
        raise Stop("Plan changed after review.")
    tf("apply", "-no-color", "-input=false", "-lock-timeout=60s", str(plan))
    plan.unlink()
    print(f"{phase}: applied.")


def setup_folder(checks):
    base = ROOT / ".bootstrap" / checks.account / checks.region
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    marker = base / "target.json"
    info = {"account": checks.account, "region": checks.region, "repo": REPO, "subject": checks.subject}
    if marker.exists() and json.loads(marker.read_text()) != info:
        raise Stop("The recorded client or trust subject differs. Inspect the existing bootstrap state.")
    if not marker.exists() and any(base.iterdir()):
        raise Stop("Unrecognized workspace. Check its provenance before continuing.")
    marker.write_text(json.dumps(info), encoding="utf-8")
    for folder in ("infra/cicd", "infra"):
        dest = base / folder
        dest.mkdir(parents=True, exist_ok=True)
        files = [*(ROOT / folder).glob("*.tf"), ROOT / folder / ".terraform.lock.hcl"]
        if {f.name for f in dest.glob("*.tf")} - {f.name for f in files}:
            raise Stop("Unexpected Terraform sources in private workspace.")
        for f in files:
            shutil.copyfile(f, dest / f.name)
    shutil.copyfile(args.config, base / "config.yaml")
    shutil.copyfile(ROOT / "policies.yml", base / "policies.yml")
    return base / "infra"


def first_install(checks):
    if args.fallback_profile:
        raise Stop("Select one authorized deployment profile for all deployment steps.")
    found = {
        name for section, name, status, _ in checks.rows if section == "Existing" and status == "FOUND"
    }
    if found.intersection({"Lambda scanner", "Scanner logs", "Scheduler group", "scanner", "scheduler"}):
        raise Stop("Runtime resources already exist. Inspect state with the client before continuing.")
    if not checks.subject or not checks.sha:
        raise Stop("Confirm the reviewed GitHub subject and revision.")
    directory = ROOT / ".bootstrap" / checks.account / checks.region
    local_state = directory / "infra" / "cicd" / "terraform.tfstate"
    if bool(found.intersection({"State bucket", *ROLES[:3]})) != local_state.exists():
        raise Stop(
            "Foundation and local state disagree. Recover the correct bootstrap state before continuing."
        )
    if local_state.exists():
        state = json.loads(local_state.read_text(encoding="utf-8"))
        if state.get("outputs", {}).get("state_bucket", {}).get("value") != checks.bucket:
            raise Stop("Wrong or incomplete local foundation state. Inspect privately before recovery.")
    if not args.plan_only and sys.stdin.isatty():
        print("Review the IAM subject, configuration, cost and deployment authorization before proceeding.")
        if (
            input(
                f"Confirm the approved AWS account ending {checks.account[-4:]} by entering all 12 digits: "
            )
            != checks.account
        ):
            raise Stop("Client account confirmation declined.")
    if checks.creating_oidc and not args.create_oidc_provider:
        raise Stop("OIDC creation was not requested.")
    if args.create_oidc_provider and not checks.creating_oidc and not local_state.exists():
        raise Stop("The GitHub provider exists. Reuse the existing provider.")
    if args.operation == "finish" and not {"State bucket", "ECR scanner", *ROLES[:3]} <= found:
        raise Stop("Complete foundation and ECR first.")
    if args.operation == "deploy" and "ECR scanner" in found:
        raise Stop("Existing repository. Verify the Terraform records before continuing to finish.")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        raise Stop("Use an authorized local terminal for first deployment.")
    if not sys.stdin.isatty() and not args.plan_only:
        raise Stop("A deployment requires an interactive terminal.")
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith(("AWS_", "TF_"))}
    env.update(
        AWS_PROFILE=args.profile,
        AWS_REGION=checks.region,
        AWS_EC2_METADATA_DISABLED="true",
        AWS_IGNORE_CONFIGURED_ENDPOINT_URLS="true",
        TF_VAR_account_id=checks.account,
        TF_INPUT="false",
    )
    if command(["git", "rev-parse", "HEAD"]) != checks.sha or command(
        ["git", "status", "--porcelain", "--untracked-files=normal"]
    ):
        raise Stop("Checkout changed during review. Re-run preflight.")
    if (
        hashlib.sha256(args.config.read_bytes() + (ROOT / "policies.yml").read_bytes()).hexdigest()
        != checks.revision
    ):
        raise Stop("Settings changed after preflight.")
    folder = setup_folder(checks)
    if args.operation == "deploy":
        if not local_state.exists() and "State bucket" in found:
            raise Stop("Existing state bucket requires its original bootstrap state.")
        cicd = dict(
            env,
            TF_VAR_github_subject=checks.subject,
            TF_VAR_create_oidc_provider=str(args.create_oidc_provider).lower(),
        )
        terraform(folder / "cicd", cicd, "foundation")
        if command(["terraform", "output", "-raw", "state_bucket"], folder / "cicd", cicd) != checks.bucket:
            raise Stop("State bucket name mismatch.")
    storage = checks.session(args.profile).client("s3", config=SDK)
    location = storage.get_bucket_location(Bucket=checks.bucket, ExpectedBucketOwner=checks.account)
    if (location["LocationConstraint"] or "us-east-1") != checks.region:
        raise Stop("Bucket region mismatch.")
    objects = storage.list_objects_v2(
        Bucket=checks.bucket, Prefix=STATE, ExpectedBucketOwner=checks.account
    )
    exists = any(o["Key"] == STATE for o in objects.get("Contents", []))
    if objects.get("IsTruncated") or any(
        o["Key"] == STATE + ".tflock" for o in objects.get("Contents", [])
    ):
        raise Stop("State could be locked. Have the client check before retrying.")
    if exists != (args.operation == "finish"):
        raise Stop("Unexpected runtime state. Review it instead of overwriting the existing installation.")
    backend = [
        f"-backend-config={k}={v}"
        for k, v in dict(
            bucket=checks.bucket,
            key=STATE,
            region=checks.region,
            use_lockfile="true",
            encrypt="true",
            allowed_account_ids=json.dumps([checks.account]),
        ).items()
    ]
    if args.operation == "deploy":
        terraform(folder, env, "repository", *backend)
        print("Next: use application.yml on main, operation publish. Approve that publication separately.")
        print("Capture the verified digest from the run summary and set BOOTSTRAP_IMAGE_URI.")
        print(f"{checks.account}.dkr.ecr.{checks.region}.amazonaws.com/{ECR}@sha256:<verified digest>")
        print("Run preflight again for the finish command.")
        return
    if not args.digest or not re.fullmatch("sha256:[0-9a-f]{64}", args.digest):
        raise Stop("Supply the approved image digest using --digest sha256:...")
    release = "scanner-" + checks.sha + "-" + checks.revision
    ecr = checks.session(args.profile).client("ecr", config=SDK)
    image = ecr.describe_images(repositoryName=ECR, imageIds=[{"imageTag": release}])["imageDetails"][0]
    if image["imageDigest"] != args.digest:
        raise Stop(
            "ECR image does not match this commit and private YAML. Check line endings and the digest."
        )
    checks.image = f"{checks.account}.dkr.ecr.{checks.region}.amazonaws.com/{ECR}@{args.digest}"
    print("Approved image matches current main and the reviewed configuration revision.")
    env["TF_VAR_image_uri"] = checks.image
    terraform(folder, env, "runtime", *backend)
    print("Runtime approved and created. Request separate verification before the first invocation.")


def parse():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("operation", choices=("preflight", "deploy", "finish"))
    cli.add_argument(
        "--config", type=Path, default=ROOT / "config.private.yaml", help="Path to private YAML"
    )
    cli.add_argument("--profile", help="Explicit named AWS profile for the verified account")
    cli.add_argument(
        "--fallback-profile",
        action="append",
        default=[],
        help="Retry denied preflight reads only. Repeat in increasing privilege order.",
    )
    cli.add_argument(
        "--deployment-profile", help="Name to suggest in the next command. No login with this flag."
    )
    cli.add_argument(
        "--report", type=Path, default=ROOT / "report.md", help="Private Markdown file, default report.md"
    )
    cli.add_argument("--debug", action="store_true", help="Print check names and results only")
    cli.add_argument("--offline", action="store_true", help="Validate local inputs only")
    cli.add_argument(
        "--legacy-subject", action="store_true", help="Use only after verifying a legacy GitHub subject"
    )
    cli.add_argument(
        "--create-oidc-provider",
        action="store_true",
        help="Allow a new provider only if IAM confirms absence",
    )
    cli.add_argument("--plan-only", action="store_true", help="Stop at the first plan with additions")
    cli.add_argument("--digest", help="Approved SHA256 digest for finish")
    opts = cli.parse_args()
    opts.config = opts.config.resolve()
    opts.report = opts.report.resolve()
    if opts.report == opts.config or (ROOT in opts.report.parents and opts.report.parent != ROOT):
        cli.error("Keep the report in the project root or a separate private location.")
    if opts.report.parent == ROOT and not re.fullmatch(
        "(?:client-)?report[.a-zA-Z0-9_-]*[.]md", opts.report.name
    ):
        cli.error("Use report.md or report-NAME.md in the project root.")
    if opts.report.suffix.lower() != ".md" or (
        opts.report.exists()
        and not opts.report.read_text(encoding="utf-8").startswith(
            "# AWS ownership | First deployment preflight"
        )
    ):
        cli.error("Choose a new private .md report location or use the existing bootstrap report.")
    if opts.operation != "preflight" and (opts.offline or opts.fallback_profile):
        cli.error("Deployment requires online verification and exactly one named profile.")
    for profile in (opts.profile, *opts.fallback_profile, opts.deployment_profile):
        if profile and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.@+-]*", profile):
            cli.error("Use a named SSO profile.")
    if opts.operation == "finish" and not re.fullmatch("sha256:[0-9a-f]{64}", opts.digest or ""):
        cli.error("Supply the reviewed sha256: digest for finish.")
    if opts.operation == "preflight" and any([opts.plan_only, opts.digest]):
        cli.error("Use --plan-only with deploy or finish and --digest with finish.")
    if opts.operation == "deploy" and opts.digest:
        cli.error("Wait for the approved GitHub publication before supplying --digest to finish.")
    if opts.config == ROOT / "config.yaml" and not opts.offline:
        cli.error("Use an ignored private client file for online checks.")
    if not opts.profile and not opts.offline:
        cli.error("Choose an explicit --profile.")
    return opts


def main():
    global args
    args = parse()
    os.umask(0o077)
    checks = None
    try:
        config = load_config(args.config)
        os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
        if config["schedule"]["enabled"] or config["ownership"]["auto_tag"]:
            raise Stop("Disable schedule and automatic tagging before bootstrap.")
        if not args.offline and config["aws"]["account_id"] == "123456789012":
            raise Stop("Replace the example account in your private settings.")
        if not args.offline and config["aws"]["home_region"] != "ap-south-1":
            raise Stop("The approved bootstrap home region is Mumbai.")
        checks = Preflight(config)
        checks.evaluate()
        if not checks.save():
            return 2
        if args.operation != "preflight":
            first_install(checks)
            checks.save(completed=args.operation)
        return 0
    except Pause as pause:
        checks.record("Operator action", pause.phase, "PAUSED", "Plan saved. Apply was not authorized.")
        checks.save(failure=pause)
        return 0 if args.plan_only else 1
    except (Exception, KeyboardInterrupt) as exc:
        detail = str(exc) if isinstance(exc, Stop) else code(exc)
        if isinstance(exc, KeyboardInterrupt):
            detail = "Operator interrupted the command. Check for partial work before retrying."
        if not checks and isinstance(exc, FileNotFoundError):
            detail = "Private configuration file not found. Copy config.yaml to config.private.yaml and edit the private copy."
        if checks:
            label = (
                f"{exc.phase} / terraform {exc.step}" if isinstance(exc, TerraformFailure) else "Stopped"
            )
            checks.record("Operator action", label, "BLOCK", detail)
            checks.save(failure=exc)
        else:
            write_report(
                [
                    "# AWS ownership | First deployment preflight",
                    "",
                    "**Blocked**",
                    "",
                    "## Blockers",
                    "",
                    "### Private configuration or tools",
                    "",
                    f"**What happened:** {detail}",
                    "",
                    "**How to fix:** " + remedy("Configuration", detail),
                    "",
                    "Retry: python bootstrap.py preflight --config config.private.yaml --profile YOUR_PROFILE",
                ]
            )
        print("Stopped:", detail, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
