---
doc_id: policy-internal-security-review
source_name: "Internal Security Review Checklist"
doc_type: policy
section: "Security"
last_updated: 2025-11-01
access_level: internal
---

# Internal Security Review Checklist

This document is for internal support/security staff only and must not be shared with
customers or quoted externally.

## Escalation criteria for suspected account compromise

Escalate to the Security on-call rotation immediately if a customer reports:

- API key usage from an unrecognized IP range combined with a spike in delete requests.
- Login from a new device followed by a bulk share-link creation event.
- Multiple failed OAuth token refresh attempts followed by a successful one from a
  different geography.

## Internal verification steps before disabling an account

1. Confirm the report against the internal fraud-signals dashboard (not customer-facing).
2. Check the access log export for the affected workspace over the trailing 7 days.
3. If compromise is confirmed, disable the workspace's API keys via the internal admin
   tool (`admin.internal.nimbus.example.com`), not the customer-facing dashboard.
4. File an incident record before notifying the customer.

## Internal SLA

Security escalations must receive an initial triage response within 30 minutes during
business hours, and within 2 hours outside business hours.
