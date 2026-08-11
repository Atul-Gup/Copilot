---
doc_id: api-endpoints-sharing
source_name: "API Reference: Sharing"
doc_type: api_docs
section: "Sharing"
last_updated: 2025-12-20
access_level: public
---

# API Reference: Sharing

## Create a share link

`POST /v1/files/{file_id}/share`

Body accepts `visibility` (`public`, `team`, or `restricted`), `password` (optional, only
valid with `restricted`), and `expires_at` (optional ISO 8601 timestamp). Requires
`sharing:manage` scope.

## Revoke a share link

`DELETE /v1/shares/{share_id}`

Immediately invalidates the link; anyone with the URL gets a 404 afterward.

## List active shares for a file

`GET /v1/files/{file_id}/shares`

Returns all active (non-expired, non-revoked) share links for the file.

## Invite a collaborator by email

`POST /v1/files/{file_id}/collaborators`

Body: `{"email": "...", "role": "viewer" | "editor"}`. The invited user must have or create
a Nimbus account to accept; the collaborator entry stays in `pending` state until then.

## Permission inheritance

Sharing settings applied at a Workspace or Folder level are inherited by everything inside
it. A more restrictive setting applied directly to a File overrides an inherited broader
setting, but not vice versa — you cannot use a file-level share to grant access broader
than its parent folder allows.
