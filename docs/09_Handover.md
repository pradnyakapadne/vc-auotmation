# Handover checklist

Use this page with the person who will operate the scanner. Record answers privately. The person taking over should be able to identify the live version and describe how to recover it without starting a deployment.

## Before the walkthrough

- [ ] Identify the client approver, AWS operator, GitHub reviewer, report reviewer and backup contact.
- [ ] Confirm the correct repository, reviewed main commit, target account and Mumbai home region.
- [ ] Locate the approved private YAML, prior working version and catalog commit. Confirm who can update the GitHub secrets.
- [ ] Identify the protected backup of local foundation state and target marker. Confirm the state bucket owner, runtime state version and recovery contact.
- [ ] Record the active and previous image digests, release IDs and matching configuration revisions. A bootstrap secret may still refer to the initial image.

## During a ten-minute demonstration

1. **Two minutes.** Open the [scan diagram](Cloud_Custodian_Architecture.drawio). Follow the timer to Lambda, the inventory reads and the email. Describe what happens when the timer is disabled.
2. **Three minutes.** Show a redacted approved message. Ask a teammate to identify coverage, missing versus unreadable tags and which team owns a template change. Use the [example](08_Report_and_Verification.md#example-to-explain-in-a-meeting) if the original contains sensitive details.
3. **Three minutes.** Open the [workflow table](05_GitHub_Workflows.md#choose-your-task). Ask which steps change only the email layout and which steps change the recipient list. Show an existing release summary privately. Keep the demonstration on completed runs.
4. **Two minutes.** Review the escalation contact, schedule status, next expected email and recovery evidence. Confirm who decides whether another scan is needed.

## Before sign-off

- [ ] Confirm that automatic tagging remains disabled and the actual schedule matches the authorized decision.
- [ ] Record the last known report time, coverage gaps, open actions, owners and due dates.
- [ ] Confirm the release variable is closed outside an approved window and environment reviewers are available.
- [ ] Agree where to record future approvals, budget checks, rollout results and incidents.
- [ ] Have the incoming operator explain how to find the last known good digest and why a configuration change needs both release workflows.
