"""Consolidated plain-text and HTML ownership report for SES."""
from collections import Counter
from html import escape
from pathlib import Path
from string import Template
from zoneinfo import ZoneInfo

TEMPLATE = Template((Path(__file__).resolve().parent.parent / "email-template.html").read_text(encoding="utf-8"))


def state(kind, resource):
    if kind == "ec2":
        return resource.get("State", {}).get("Name", "unknown")
    if kind == "elastic-ip":
        return "associated" if resource.get("AssociationId") else "allocated-unassociated"
    if kind == "ecs-task":
        return resource.get("lastStatus", "unknown")
    if kind == "ecs-service":
        if "runningCount" in resource:
            return f"{resource.get('status', 'unknown')} ({resource['runningCount']}/{resource.get('desiredCount', '?')} tasks)"
    if kind == "app-elb":
        return resource.get("State", {}).get("Code", "unknown")
    if kind == "elb":
        return "provisioned"  # Classic ELB inventory does not establish health.
    for key in ("State", "Status", "status", "DBInstanceStatus", "TableStatus"):
        if isinstance(resource.get(key), str):
            return resource[key]
    if kind in ("s3", "rds-param-group", "rds-cluster-param-group", "rds-subnet-group", "app-elb-target-group"):
        return "not-applicable"
    return "unknown"
def render(config, observed, sources, rows):
    counts = Counter(row["initial"] for row in rows)
    complete = sum(source["status"] == "complete" for source in sources.values())
    issues = counts["missing"] + counts["unknown"]
    partial = (not sources or complete != len(sources) or counts["unknown"]
               or any(row["reason"].startswith("lookup-") for row in rows))
    status = "Partial" if partial else "Complete"
    stamp = observed.astimezone(ZoneInfo(config["schedule"]["timezone"]))
    subject = f"[AWS ownership] {status} | Review {issues} | {config['aws']['account_id']} | {stamp.date()}"
    values = {
        "account": config["aws"]["account_id"],
        "observed": stamp.strftime("%d %b %Y %H:%M %Z"),
        "regions": ", ".join(config["aws"]["regions"] + (["global"] if config["aws"]["include_global"] else [])),
        "status": status, "total": len(rows), "compliant": counts["compliant"],
        "missing": counts["missing"], "unknown": counts["unknown"],
        "unsupported": counts["unsupported"], "complete": complete, "checks": len(sources),
    }
    plain = "\n".join([
        subject, f"{values['observed']} | {values['regions']}",
        f"Resources {len(rows)} | Owner present {counts['compliant']} | Missing {counts['missing']} | Unverified {counts['unknown']} | Unsupported {counts['unsupported']}",
        f"Coverage {complete} of {len(sources)} checks complete.",
        "Open the attached Excel report for all resources, coverage errors and reviewer comments.",
        "Read Summary first, then filter All resources by tag status. Unsupported items are excluded from the missing-owner count.",
        "Created through is evidence for review. Inferred instance-launch association is labelled explicitly.",
        "Report only. No resource tags were changed.",
    ])
    html = TEMPLATE.substitute({key: escape(str(value)) for key, value in values.items()})
    return subject, plain, html, status
