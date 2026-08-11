---
doc_id: faq-api-rate-limits
source_name: "API Rate Limits FAQ"
doc_type: faq
section: "API"
last_updated: 2025-04-18
access_level: public
---

# API Rate Limits FAQ

## What is the API rate limit?

The Nimbus API allows **100 requests per minute** per API key. Requests beyond this limit
receive an HTTP 429 response.

## Does the rate limit differ by plan?

No, all plans currently share the same rate limit of 100 requests per minute per key.

## How do I know how close I am to the limit?

Every API response includes an `X-RateLimit-Remaining` header showing how many requests
you have left in the current window.

## What should I do if I hit the rate limit?

Back off and retry using an exponential delay. See the Rate Limit Errors troubleshooting
guide for recommended retry logic.
