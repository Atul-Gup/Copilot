# Support Knowledge Copilot — Evaluation Report

Generated: 2026-08-10 15:02 UTC  
Full-pipeline strategy: `hybrid`  
Golden set size: 58 questions

## Headline

Hybrid retrieval (RRF + rerank) achieved a **95.6%** correct-source retrieval rate, vs **95.6%** for dense-only retrieval — a **+0.0 point** change.

## Retrieval strategy comparison (no chat completions)

| Strategy | Hit rate |
|---|---|
| Dense only | 95.6% |
| Sparse (BM25) only | 91.1% |
| Hybrid (RRF, no rerank) | 95.6% |
| Hybrid (RRF + LLM rerank) | 95.6% |

### By category

| Category | Dense only | Sparse (BM25) only | Hybrid (RRF, no rerank) | Hybrid (RRF + LLM rerank) |
|---|---|---|---|---|
| ambiguous | 87.5% | 75.0% | 75.0% | 75.0% |
| multi_doc | 100.0% | 100.0% | 100.0% | 100.0% |
| outdated_trap | 80.0% | 100.0% | 100.0% | 100.0% |
| simple_lookup | 100.0% | 90.0% | 100.0% | 100.0% |

## Full pipeline metrics (strategy=`hybrid`)

| Metric | Value |
|---|---|
| N | 58 |
| Retrieval hit rate | 95.6% |
| Answer correctness rate | 84.4% |
| Citation support rate | 79.6% |
| Correct refusal rate | 100.0% |
| False refusal rate | 8.9% |
| Avg confidence | 0.625 |

### By category

| Category | N | Hit rate | Correctness | Citation support | Correct refusal | False refusal | Avg confidence |
|---|---|---|---|---|---|---|---|
| ambiguous | 8 | 75.0% | 37.5% | 46.4% | n/a | 50.0% | 0.483 |
| multi_doc | 12 | 100.0% | 91.7% | 79.9% | n/a | 0.0% | 0.785 |
| no_answer | 13 | n/a | n/a | n/a | 100.0% | n/a | 0.000 |
| outdated_trap | 5 | 100.0% | 80.0% | 100.0% | n/a | 0.0% | 0.934 |
| simple_lookup | 20 | 100.0% | 100.0% | 87.5% | n/a | 0.0% | 0.914 |

## Per-question detail

| ID | Category | Question | Retrieval Hit | Answer Correct | Citation Support | No-Answer (exp/actual) | Confidence |
|---|---|---|---|---|---|---|---|
| q001 | simple_lookup | What plans does Nimbus offer and what does each include? | Yes | Yes | 100.0% | False/False | 1.000 |
| q002 | simple_lookup | What payment methods does Nimbus accept? | Yes | Yes | 100.0% | False/False | 1.000 |
| q003 | simple_lookup | Where can I find my past invoices? | Yes | Yes | 50.0% | False/False | 0.650 |
| q004 | simple_lookup | How do I reset my password if I forgot it, and how long is the reset link valid? | Yes | Yes | 100.0% | False/False | 1.000 |
| q005 | simple_lookup | If I delete my account, is it immediate or is there a grace period? | Yes | Yes | 100.0% | False/False | 1.000 |
| q006 | simple_lookup | What is the maximum file size I can upload on the Business plan? | Yes | Yes | 100.0% | False/False | 1.000 |
| q007 | simple_lookup | Does the Nimbus mobile app support offline access? | Yes | Yes | 50.0% | False/False | 0.650 |
| q008 | simple_lookup | What are the two API key scopes and what can each do? | Yes | Yes | 100.0% | False/False | 1.000 |
| q009 | simple_lookup | How long does a team invite link stay valid before it expires? | Yes | Yes | 100.0% | False/False | 1.000 |
| q010 | simple_lookup | What command installs the Nimbus Python SDK? | Yes | Yes | 100.0% | False/False | 1.000 |
| q011 | simple_lookup | What HTTP header is used to authenticate API requests with an API key? | Yes | Yes | 100.0% | False/False | 1.000 |
| q012 | simple_lookup | How long do OAuth access tokens and refresh tokens last? | Yes | Yes | 100.0% | False/False | 1.000 |
| q013 | simple_lookup | What happens when I delete a file through the API — is it gone immediately? | Yes | Yes | 100.0% | False/False | 0.700 |
| q014 | simple_lookup | What is the default and maximum page size when listing files through the API? | Yes | Yes | 100.0% | False/False | 1.000 |
| q015 | simple_lookup | What are the three visibility options when creating a share link? | Yes | Yes | 100.0% | False/False | 1.000 |
| q016 | simple_lookup | What error code is returned for an HTTP 429 response? | Yes | Yes | 0.0% | False/False | 0.570 |
| q017 | simple_lookup | How long are access and activity logs retained before being purged? | Yes | Yes | 50.0% | False/False | 0.770 |
| q018 | simple_lookup | How is a refund paid out, and how long does it take? | Yes | Yes | 100.0% | False/False | 0.940 |
| q019 | simple_lookup | What are the possible causes of a 403 Forbidden error? | Yes | Yes | 100.0% | False/False | 1.000 |
| q020 | simple_lookup | What is the desktop sync client's single-file size limit? | Yes | Yes | 100.0% | False/False | 1.000 |
| q021 | multi_doc | If someone is removed from my team, are the API keys they created still valid? | Yes | Yes | 100.0% | False/False | 1.000 |
| q022 | multi_doc | If I delete my account, how long do I have to change my mind, and what ultimately happens to my files? | Yes | Yes | 100.0% | False/False | 1.000 |
| q023 | multi_doc | Does using the chunked upload endpoint let me exceed my plan's normal per-upload size limit? | Yes | Yes | 100.0% | False/False | 0.700 |
| q024 | multi_doc | Is the desktop sync client's file size limit the same as the API's upload limit? | Yes | Yes | 50.0% | False/False | 0.770 |
| q025 | multi_doc | I'm getting 403 errors after being removed from a team — how do API key scopes factor into that? | Yes | Yes | 100.0% | False/False | 0.700 |
| q026 | multi_doc | How does HMAC request signing relate to API key authentication, and which plan supports it? | Yes | Yes | 75.0% | False/False | 0.863 |
| q027 | multi_doc | If I create a new webhook endpoint today, which payload format will it use, and when was that format introduced? | Yes | No | 50.0% | False/False | 0.800 |
| q028 | multi_doc | How does the current Sharing API relate to the old share-links endpoint? | Yes | Yes | 50.0% | False/False | 0.500 |
| q029 | multi_doc | If a folder's sharing is restricted but I try to share one file inside it more broadly, does that work? | Yes | Yes | 100.0% | False/False | 0.700 |
| q030 | multi_doc | If an upload fails with a checksum mismatch and I retry with the same Idempotency-Key, could that create a conflict? | Yes | Yes | 33.3% | False/False | 0.533 |
| q031 | multi_doc | If I'm on the Free plan and go over my storage quota, will I be charged, and can that charge be refunded? | Yes | Yes | 100.0% | False/False | 0.920 |
| q032 | multi_doc | If my uploads keep timing out, what SDK setting should I check, and how does the SDK handle large files by default? | Yes | Yes | 100.0% | False/False | 0.940 |
| q033 | ambiguous | How do I fix an upload error? | Yes | Yes | 100.0% | False/False | 0.988 |
| q034 | ambiguous | Why isn't my integration working? | Yes | No | 0.0% | False/True | 0.000 |
| q035 | ambiguous | How do I manage who has access to my files? | Yes | Yes | 100.0% | False/False | 1.000 |
| q036 | ambiguous | What happens when I remove someone from my team? | Yes | Yes | 100.0% | False/False | 1.000 |
| q037 | ambiguous | How do I get help with a billing problem? | Yes | No | 0.0% | False/True | 0.000 |
| q038 | ambiguous | My API request is failing — what should I do? | Yes | No | 71.4% | False/False | 0.877 |
| q039 | ambiguous | How do I secure my account and API access? | No | No | 0.0% | False/True | 0.000 |
| q040 | ambiguous | How does versioning work for the Nimbus API? | No | No | 0.0% | False/True | 0.000 |
| q041 | outdated_trap | What is the API rate limit? | Yes | Yes | 100.0% | False/False | 1.000 |
| q042 | outdated_trap | How many requests per minute can I make with a single API key? | Yes | Yes | 100.0% | False/False | 0.700 |
| q043 | outdated_trap | I read that Nimbus only allows 100 requests per minute per API key — is that still accurate? | Yes | Yes | 100.0% | False/False | 1.000 |
| q044 | outdated_trap | Is the API rate limit the same across all Nimbus plans? | Yes | No | 100.0% | False/False | 1.000 |
| q045 | outdated_trap | What status code do I get if I exceed the rate limit, and what is the current limit? | Yes | Yes | 100.0% | False/False | 0.970 |
| q046 | no_answer | Does Nimbus support single sign-on (SSO) with Okta or SAML? | No | n/a | 0.0% | True/True | 0.000 |
| q047 | no_answer | Does Nimbus offer two-factor authentication (2FA) for user accounts? | No | n/a | 0.0% | True/True | 0.000 |
| q048 | no_answer | Does the Nimbus mobile app support push notifications? | No | n/a | 0.0% | True/True | 0.000 |
| q049 | no_answer | Does Nimbus provide a signed Data Processing Agreement (DPA) for GDPR compliance? | No | n/a | 0.0% | True/True | 0.000 |
| q050 | no_answer | Can I self-host or deploy Nimbus on-premise? | No | n/a | 0.0% | True/True | 0.000 |
| q051 | no_answer | What is Nimbus's uptime SLA guarantee? | No | n/a | 0.0% | True/True | 0.000 |
| q052 | no_answer | Is Nimbus SOC 2 or ISO 27001 certified? | No | n/a | 0.0% | True/True | 0.000 |
| q053 | no_answer | Can I export my files and their metadata as a CSV report? | No | n/a | 0.0% | True/True | 0.000 |
| q054 | no_answer | Does Nimbus support custom domains for shared links? | No | n/a | 0.0% | True/True | 0.000 |
| q055 | no_answer | Is there a native Slack or Zapier integration for Nimbus? | No | n/a | 0.0% | True/True | 0.000 |
| q056 | no_answer | Does Nimbus offer a GraphQL API in addition to the REST API? | No | n/a | 0.0% | True/True | 0.000 |
| q057 | no_answer | Can I restrict API access to specific IP addresses (IP allowlisting)? | No | n/a | 0.0% | True/True | 0.000 |
| q058 | no_answer | Does the Nimbus web app support dark mode? | No | n/a | 0.0% | True/True | 0.000 |
