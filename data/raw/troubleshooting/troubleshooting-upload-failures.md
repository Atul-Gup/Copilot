---
doc_id: troubleshooting-upload-failures
source_name: "Upload Failures Troubleshooting Guide"
doc_type: troubleshooting
section: "File Uploads"
last_updated: 2025-11-28
access_level: public
---

# Upload Failures Troubleshooting Guide

## Upload fails immediately with "413 Payload Too Large"

Your file exceeds the per-upload size limit for your plan (5 GB on Free/Pro, 50 GB on
Business). Use the chunked upload endpoint (`POST /v1/files/chunked`) for large files
instead of the single-request upload endpoint.

## Upload hangs at a fixed percentage and times out

This is usually a network issue rather than a Nimbus outage. Try:

1. Switching networks (disable VPN if active).
2. Reducing the chunk size in the SDK config (`chunk_size_mb`, default 8 MB).
3. Checking `status.nimbus.example.com` for active incidents.

## "Checksum mismatch" error after upload completes

The uploaded bytes didn't match the checksum sent in the `Content-MD5` header. Recompute
the checksum after any client-side transformation (e.g., line-ending conversion) and
retry. This is the most common cause of silent corruption reports.

## Duplicate files after a retried upload

If an upload times out client-side but actually completed server-side, retrying creates a
duplicate. Use the `Idempotency-Key` header on upload requests to make retries safe —
Nimbus will return the original file instead of creating a duplicate when the same key is
reused within 24 hours.
