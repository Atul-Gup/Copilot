---
doc_id: onboarding-sdk-quickstart
source_name: "SDK Quickstart"
doc_type: onboarding
section: "API"
last_updated: 2025-09-12
access_level: public
---

# SDK Quickstart

## Installing the Python SDK

```
pip install nimbus-sdk
```

## Authenticating

```python
from nimbus import Client

client = Client(api_key="YOUR_API_KEY")
```

The SDK reads `NIMBUS_API_KEY` from the environment automatically if `api_key` isn't
passed explicitly.

## Uploading your first file

```python
client.files.upload("report.pdf", folder_id="root")
```

Files under 100 MB are uploaded in a single request by default; larger files are
automatically split into chunks by the SDK using the chunked upload endpoint.

## Listing files

```python
for f in client.files.list(folder_id="root"):
    print(f.name, f.size_bytes)
```

## Handling errors

The SDK raises `NimbusRateLimitError` on HTTP 429 and `NimbusAuthError` on 401/403,
both subclasses of `NimbusAPIError`. The SDK does not automatically retry rate-limited
requests — wrap calls in your own retry logic if needed.
