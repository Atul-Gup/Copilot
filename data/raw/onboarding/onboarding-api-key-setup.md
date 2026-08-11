---
doc_id: onboarding-api-key-setup
source_name: "API Key Setup Guide"
doc_type: onboarding
section: "API"
last_updated: 2025-09-05
access_level: public
---

# API Key Setup Guide

## Generating an API key

Go to **Developer Settings > API Keys > Generate New Key**. Choose a scope of `read-only`
or `read-write`, and optionally restrict the key to a specific workspace.

## Storing your key securely

Treat API keys like passwords. Never commit them to source control or embed them in
client-side/browser code — proxy requests through your own backend instead. Nimbus shows
the full key value only once, at creation time.

## Rotating a key

Generate a replacement key before revoking the old one to avoid downtime, update your
services to use the new key, then revoke the old key from **Developer Settings > API
Keys**. Revocation is immediate and cannot be undone.

## Key scopes

- `read-only`: can list and download files/folders, cannot create, modify, or delete.
- `read-write`: full access to all endpoints the key's workspace scope allows.

Each key inherits the workspace access of the team member who created it; deactivating
that team member also deactivates any keys they generated.
