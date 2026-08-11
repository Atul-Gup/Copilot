---
doc_id: troubleshooting-auth-errors
source_name: "Authentication Errors Troubleshooting Guide"
doc_type: troubleshooting
section: "Authentication"
last_updated: 2025-12-02
access_level: public
---

# Authentication Errors Troubleshooting Guide

## 401 Unauthorized

This means the request did not include a valid API key, or the key was malformed. Check
that you're sending the key in the `Authorization: Bearer <key>` header, not as a query
parameter.

## 403 Forbidden

The API key is valid but doesn't have permission for the requested resource. This
typically happens when:

- The API key belongs to a team member who was removed from the team.
- The key is scoped to `read-only` but the request is a write operation.
- The resource belongs to a different team than the one the key was issued under.

## "Invalid or expired token" on OAuth requests

OAuth access tokens expire after 1 hour. Use the refresh token to obtain a new access
token via `POST /oauth/token` with `grant_type=refresh_token`. Refresh tokens themselves
expire after 90 days of inactivity.

## API key stopped working after rotation

If you rotated your API key from the dashboard, the old key is invalidated immediately.
Update all services using the old key with the newly generated one — there is no grace
period for rotated keys.
