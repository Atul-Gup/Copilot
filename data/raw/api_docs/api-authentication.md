---
doc_id: api-authentication
source_name: "API Reference: Authentication"
doc_type: api_docs
section: "Authentication"
last_updated: 2025-12-20
access_level: public
---

# API Reference: Authentication

## API key authentication

Send the key in the `Authorization` header on every request:

```
Authorization: Bearer nb_live_xxxxxxxxxxxxxxxx
```

API keys do not expire on their own; they remain valid until manually revoked.

## OAuth 2.0 authentication

For apps acting on behalf of a Nimbus user, use the Authorization Code flow:

1. Redirect the user to `GET /oauth/authorize` with `client_id`, `redirect_uri`, and
   `scope`.
2. Exchange the returned `code` for tokens via `POST /oauth/token`.
3. Access tokens expire after 1 hour; refresh tokens expire after 90 days of inactivity.

## Scopes

| Scope | Description |
|---|---|
| `files:read` | List and download files/folders |
| `files:write` | Create, modify, delete files/folders |
| `sharing:manage` | Create and revoke share links |
| `webhooks:manage` | Configure webhook endpoints |

## Request signing (Business plan only)

Business plan workspaces can additionally require HMAC request signing using a shared
secret, configured under **Developer Settings > Security**. When enabled, unsigned
requests are rejected with 401 even if the API key is valid.
