---
doc_id: troubleshooting-rate-limit-errors
source_name: "Rate Limit Errors Troubleshooting Guide"
doc_type: troubleshooting
section: "API"
last_updated: 2026-02-15
access_level: public
---

# Rate Limit Errors Troubleshooting Guide

## Getting "429 Too Many Requests"

As of API v3.2, each API key is allowed **300 requests per minute** (raised from the
previous 100/minute limit — see the v3.2 release notes). If you're consistently hitting
429s, check whether multiple services share the same API key and consider issuing
separate keys per service so each gets its own quota.

## Recommended retry strategy

On a 429, read the `Retry-After` header (seconds) and wait at least that long before
retrying. For general request failures, use exponential backoff with jitter starting at
500ms, doubling up to a 30s cap, with a maximum of 5 attempts.

## Bursts vs. sustained load

The 300/minute limit is enforced as a sliding window, not a fixed per-minute bucket, so
short bursts above the average rate are fine as long as the trailing 60-second total stays
under 300.

## Rate limits on webhook delivery

Outbound webhook deliveries are not subject to the API rate limit; they're queued and
delivered at a controlled rate independent of your API usage.
