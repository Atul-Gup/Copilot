---
doc_id: api-endpoints-files
source_name: "API Reference: Files"
doc_type: api_docs
section: "Files"
last_updated: 2025-12-20
access_level: public
---

# API Reference: Files

## Upload a file

`POST /v1/files`

Single-request upload for files up to 100 MB. Requires `files:write` scope. Accepts an
optional `Idempotency-Key` header to make retries safe.

## Chunked upload

`POST /v1/files/chunked`

Required for files larger than 100 MB, and mandatory above the plan's per-upload limit
bypass is not possible — chunking does not raise the 5 GB/50 GB plan limit, it only allows
uploading in smaller pieces. Initiate with `POST /v1/files/chunked/init`, upload parts with
`PUT /v1/files/chunked/{upload_id}/parts/{part_number}`, then finalize with
`POST /v1/files/chunked/{upload_id}/complete`.

## Download a file

`GET /v1/files/{file_id}/content`

Requires `files:read` scope. Supports HTTP range requests for partial downloads.

## List files

`GET /v1/files?folder_id={folder_id}&limit=100&cursor={cursor}`

Returns paginated results, 100 per page by default (max 500). Use the `cursor` field from
the response to fetch the next page.

## Delete a file

`DELETE /v1/files/{file_id}`

Soft-deletes the file into the workspace's trash for 30 days before permanent removal.
Requires `files:write` scope.
