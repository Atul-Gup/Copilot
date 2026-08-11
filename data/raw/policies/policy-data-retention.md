---
doc_id: policy-data-retention
source_name: "Data Retention Policy"
doc_type: policy
section: "Data Retention"
last_updated: 2025-07-01
access_level: public
---

# Data Retention Policy

## Deleted files

Deleted files move to the workspace trash and are recoverable for 30 days, after which
they are permanently purged from primary storage. Backup snapshots may retain deleted
file content for up to an additional 30 days for disaster-recovery purposes only, and are
not accessible through normal product features.

## Deleted accounts

Account deletion (see the Account Management FAQ) has a 14-day grace period, followed by
permanent deletion of all files, metadata, and API keys. This is irreversible after the
grace period ends.

## Access and activity logs

Access logs (login events, API request metadata) are retained for 12 months for security
and audit purposes, then automatically purged. Business plan workspaces can request log
export before purging via support.

## Data residency

Customer data is stored in the region selected at workspace creation (US or EU). Data does
not move between regions after creation without an explicit migration request.
