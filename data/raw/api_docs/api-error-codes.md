---
doc_id: api-error-codes
source_name: "API Reference: Error Codes"
doc_type: api_docs
section: "Errors"
last_updated: 2025-12-20
access_level: public
---

# API Reference: Error Codes

## Error response format

All errors return a JSON body: `{"error": {"code": "...", "message": "...", "request_id":
"..."}}`. Include `request_id` when contacting support about a specific failed request.

## HTTP status to error code mapping

| HTTP Status | Error Code | Meaning |
|---|---|---|
| 400 | `invalid_request` | Malformed request body or missing required field |
| 401 | `unauthorized` | Missing, malformed, or invalid API key/token |
| 403 | `forbidden` | Valid credentials, insufficient permission for this resource |
| 404 | `not_found` | Resource doesn't exist or was deleted |
| 409 | `conflict` | Idempotency key reused with a different request body |
| 413 | `payload_too_large` | File exceeds plan's per-upload size limit |
| 422 | `checksum_mismatch` | Uploaded content didn't match provided checksum |
| 429 | `rate_limited` | Too many requests; see `Retry-After` header |
| 500 | `internal_error` | Unexpected server error; safe to retry with backoff |
| 503 | `service_unavailable` | Temporary outage; check status page before retrying |

## Idempotency conflicts

A 409 `conflict` means you reused an `Idempotency-Key` with a request body that doesn't
match the original request that used that key. Idempotency keys are scoped per-endpoint
and expire after 24 hours.
