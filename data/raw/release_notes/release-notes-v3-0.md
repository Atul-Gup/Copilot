---
doc_id: release-notes-v3-0
source_name: "Release Notes v3.0"
doc_type: release_notes
section: "Releases"
last_updated: 2025-06-01
access_level: public
---

# Release Notes v3.0

Released 2025-06-01.

## New: Sharing API

Introduced `POST /v1/files/{file_id}/share`, `DELETE /v1/shares/{share_id}`, and
`GET /v1/files/{file_id}/shares` for programmatic control of share links, previously only
available from the web app.

## New: Collaborator invites via API

Added `POST /v1/files/{file_id}/collaborators` to invite collaborators by email
programmatically.

## Changed: Default share link visibility

New share links now default to `restricted` visibility instead of `public`. Existing links
created before this release keep their original visibility.

## Deprecated

The legacy `/v0/share-links` endpoint is deprecated and will be removed in a future major
version. Migrate to the `/v1/files/{file_id}/share` endpoints described above.
