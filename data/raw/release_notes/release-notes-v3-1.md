---
doc_id: release-notes-v3-1
source_name: "Release Notes v3.1"
doc_type: release_notes
section: "Releases"
last_updated: 2025-09-15
access_level: public
---

# Release Notes v3.1

Released 2025-09-15.

## New: Webhook payload format v2

Webhook events now use a flatter `event.data` envelope. Old integrations continue
receiving v1 payloads unless you opt in to v2 from **Developer Settings > Webhooks >
Payload Version**. v1 payload support will be removed in a future release — new webhook
endpoints created after this release default to v2.

## New: Idempotency-Key support

Upload and collaborator-invite endpoints now accept an `Idempotency-Key` header to make
retries safe, as documented in the Files and Sharing API references.

## Fixed

- Fixed an issue where removing a team member did not immediately revoke API keys they had
  generated.
- Fixed incorrect `X-RateLimit-Remaining` values under sustained burst traffic.

## Migration guide: v1 to v2 webhook payloads

v1 payloads nested event data under `payload.attributes`; v2 payloads move this to a
top-level `data` field and rename `event_type` to `type`. See the developer docs site for
a full field-by-field mapping.
