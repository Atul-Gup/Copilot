---
doc_id: release-notes-v3-2
source_name: "Release Notes v3.2"
doc_type: release_notes
section: "Releases"
last_updated: 2026-02-10
access_level: public
---

# Release Notes v3.2

Released 2026-02-10.

## Changed: API rate limit raised to 300 requests/minute

The per-API-key rate limit is raised from 100 requests/minute to **300 requests/minute**,
enforced as a sliding 60-second window. This supersedes the limit described in older FAQ
and documentation pages published before this release — if you see "100 requests per
minute" anywhere, that page is out of date.

## New: HMAC request signing (Business plan)

Business plan workspaces can now require HMAC-SHA256 request signing in addition to API
key authentication, configurable under **Developer Settings > Security**.

## New: Chunked upload size limit raised

The Business plan per-upload limit is raised from 20 GB to 50 GB. Free and Pro plan limits
are unchanged at 5 GB.

## Fixed

- Fixed a bug where `GET /v1/files` pagination cursors could expire mid-pagination for
  very large folders.
- Fixed webhook retry backoff not respecting the documented 24-hour retry window in some
  regions.
