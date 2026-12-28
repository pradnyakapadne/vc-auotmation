# Source only in protected release steps. Never stream private command output.
set -euo pipefail
umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
exec 2>"$work/error.log"
stage="Release setup"

# Only emit recognized diagnostic fields. Raw output may contain the entire YAML,
# plans, credentials, addresses or injected workflow commands.
fail_release() {
  local status=$1
  trap - ERR
  printf '::error::%s failed (exit %s)\n' "$stage" "$status"
  python - "$work/error.log" <<'PY'
import re
import sys
from pathlib import Path

log = Path(sys.argv[1]).read_text(errors="replace")
log = re.sub(r"\x1b\[[0-9;]*m", "", log)
errors = re.split(r"(?m)^Error: ", log)
for error in (errors[1:] or errors)[:6]:
    fields = []
    if "identity-based policy" in error or "AccessDenied" in error:
        fields.append("Permission check failed")
    if "precondition" in error.lower() and "ECR" in error:
        fields.append("Image URI must match the deployment ECR repository")
    if "var.image_uri" in error:
        fields.append("Check BOOTSTRAP_IMAGE_URI account, region, repository and digest")
    if "aws_lambda_function.scanner" in error:
        fields.append("Scanner Lambda")
    for pattern in [
        r"\b(?:AccessDenied(?:Exception)?|UnauthorizedOperation|InvalidParameter(?:Value)?Exception|ValidationException|ExpiredToken(?:Exception)?|ResourceNotFoundException|ResourceConflictException|ImageNotFoundException|RepositoryNotFoundException|ThrottlingException|NoSuchKey|PreconditionFailed|InvalidClientTokenId|InvalidIdentityToken|RequestTimeout|ResourceNotFound|ValidationError|NoSuchEntity|InvalidParameter|AccessDeniedException|NotFoundException|NoSuchBucket|InvalidRequestException|InvalidParameterValue|InvalidRequest|ResourceNotFoundException|KMSAccessDeniedException|OperationAborted|Forbidden)\b",
        r"\b(?:Invalid value for (?:input )?variable|Invalid SES destination|Unknown or missing configuration fields|Unsupported service|Invalid scope|Invalid owner tag key|Duplicate configuration key|Invalid daily schedule|Invalid standalone account|Use exact lowercase @domains|Unknown AWS region|Resource precondition failed|Error acquiring the state lock|Error releasing the state lock|Error loading state|Unsupported attribute|Invalid function argument|Invalid index|Failed to query available provider packages|Inconsistent dependency lock file|Insufficient permissions|No valid credential sources found|Invalid provider configuration|Invalid for_each argument|Invalid count argument|Failed to read|Failed to load|Error in function call|Invalid template interpolation value|Failed to instantiate provider|Error configuring Terraform AWS Provider)\b",
        r"\b(?:StatusCode|Status code): [1-5]\d{2}\b",
        r"\b(?:iam|sts|s3|ecr|lambda|logs|scheduler|ses|kms|events|tag|ec2):[A-Z][a-zA-Z]{2,60}\b",
        r"\b(?:IAM|STS|S3|ECR|Lambda|CloudWatch Logs|Scheduler|SES):? (?:Get|List|Put|Head|Describe|Delete|Update|Create|BatchGet)[A-Za-z]{2,60}\b",
        r"\b(?:aws_[a-z_]+\.(?:scanner|scheduler|eod|poc)|var\.(?:account_id|image_uri))\b",
        r"\b(?:main|permissions|variables|outputs|versions)\.tf line [0-9]{1,5}\b",
    ]:
        fields.extend(re.findall(pattern, error)[:3])
    for clue in ("no identity-based policy allows", "explicit deny", "Error locking state", "Invalid reference", "not authorized", "context deadline exceeded", "Use the approved account's ECR repository", "Use a digest from the existing regional scanner repository", "Check the approved account, regional scope and mandatory report-only setting"):
        if clue in error:
            fields.append(clue)
    if not fields:
        fields.append("Unrecognized error. Raw details withheld.")
    print("Diagnostic:", " | ".join(dict.fromkeys(fields)))
PY
  exit "$status"
}
trap 'fail_release $?' ERR
