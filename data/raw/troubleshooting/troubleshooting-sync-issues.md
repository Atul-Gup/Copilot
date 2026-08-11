---
doc_id: troubleshooting-sync-issues
source_name: "Sync & Webhook Issues Troubleshooting Guide"
doc_type: troubleshooting
section: "Sync"
last_updated: 2025-10-30
access_level: public
---

# Sync & Webhook Issues Troubleshooting Guide

## Desktop client shows "Sync conflict"

This happens when the same file is edited offline on two devices before either can sync.
Nimbus keeps both versions, renaming the older one to `filename (conflicted copy on
<date>).ext`. Manually merge the changes and delete the copy you no longer need.

## Files stuck in "Syncing..." indefinitely

1. Confirm the file isn't larger than the sync client's 20 GB single-file limit (separate
   from the API upload limit).
2. Check available local disk space — the client needs temporary headroom equal to the
   file size.
3. Restart the sync client from the system tray icon; this clears its in-memory queue
   without affecting already-synced files.

## Webhooks aren't firing

Verify the webhook endpoint returns a 2xx status within 5 seconds — Nimbus treats timeouts
and non-2xx responses as failures and retries with backoff for up to 24 hours before
disabling the webhook. Check **Developer Settings > Webhooks > Delivery Log** to see the
failure reason for each attempt.

## Webhook payloads look different after upgrading

Webhook payload format v2 was introduced in release v3.1 and changed the `event.data`
envelope structure. See the v3.1 release notes for the migration guide if you're still
consuming v1 payloads.
