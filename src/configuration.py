"""Revision of settings that require Terraform-managed infrastructure."""
import hashlib
import json


def infrastructure_revision(config, policy_bytes):
    settings = {key: config[key] for key in ("aws", "schedule", "services")}
    # Match Terraform jsonencode, including its HTML and Unicode escaping.
    encoded = json.dumps(settings, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    for value, escaped in [("&", "\\u0026"), ("<", "\\u003c"), (">", "\\u003e"),
                           ("\u2028", "\\u2028"), ("\u2029", "\\u2029")]:
        encoded = encoded.replace(value, escaped)
    return hashlib.sha256(encoded.encode("utf-8") + policy_bytes).hexdigest()
