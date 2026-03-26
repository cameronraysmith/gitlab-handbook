---
title: "Artifact Registry ADR 020: Authentication Flow"
owning-stage: "~devops::package"
description: "Authentication design for the Artifact Registry"
toc_hide: true
---

<!-- Design Documents often contain forward-looking statements -->
<!-- vale gitlab.FutureTense = NO -->

## Status

**Paused.** This ADR is under revision. The content below may be outdated and should not be relied upon.

## Context

The Artifact Registry is a satellite service separate from the GitLab Rails monolith. Clients authenticate with tokens issued by GitLab Rails (PATs, group/project access tokens, CI job tokens), but the Artifact Registry cannot validate these tokens directly. A token exchange mechanism is needed to convert client credentials into cryptographically verifiable JWTs that the Artifact Registry can trust.

Additionally, only GitLab instances with the Artifact Registry add-on should be able to use the service.

Three artifact formats present credentials differently:

- **Docker**: HTTP basic auth with OCI token auth challenge/response
- **Maven**: HTTP basic auth or custom HTTP header
- **npm**: Bearer token

Despite these protocol differences, all clients use the same authentication pattern: the Artifact Registry acts as the sole intermediary between clients and GitLab Rails' token exchange endpoint. This is required because the Artifact Registry must resolve the namespace from the request URL before constructing the scope for the JWT exchange with GitLab Rails <!-- TODO: link to ADR-022 once merged -->
(see ADR-022: Namespace Decoupling). Client credentials are always proxied through the Artifact Registry.

### Existing Infrastructure

GitLab Rails already has a JWT token exchange endpoint (`GET /jwt/auth`) used by the Container Registry and Dependency Proxy. This endpoint:

- Validates credentials through `Gitlab::Auth.find_for_git_client`, which handles PATs, access tokens, and CI job tokens uniformly
- Dispatches to service classes based on a `?service=` parameter via `JwtController`
- Exposes public keys for verification at the JWKS endpoint (`/oauth/discovery/keys`)

## Decision

**Reuse GitLab Rails' existing JWT token exchange endpoint (`GET /jwt/auth`), adding the Artifact Registry as a new service audience.**

All client authentication flows through the Artifact Registry, which proxies the token exchange with GitLab Rails.

### Token Exchange Categories

| Category | Clients | Behavior |
|----------|---------|----------|
| **Transparent JWT exchange** | Docker (OCI), npm, Maven | Client sends credentials to the Artifact Registry, which resolves the namespace, constructs the scope, and proxies the exchange with GitLab Rails on the client's behalf |
| **Identity token exchange** | Frontend | The frontend obtains an identity token from GitLab Rails using its session cookie (same-domain), then sends it to the Artifact Registry which will perform a transparent exchange |

### Authentication Flow

#### Transparent JWT exchange

```mermaid
sequenceDiagram
    participant C as Client (Docker / npm / Maven)
    participant AR as Artifact Registry
    participant GR as GitLab Rails /jwt/auth

    Note over C,GR: Transparent JWT Exchange

    C->>AR: 1. Request with credentials (basic auth or bearer token)
    AR->>AR: 2. Extract credentials, resolve namespace from URL
    AR->>GR: 3. GET /jwt/auth?service=artifact_registry&scope=<resource_scope> (proxied credentials)
    GR->>GR: 4. Validate credentials, check org membership, determine role
    GR->>AR: 5. Signed JWT (role may be empty if checks fail)
    AR->>AR: 6. Verify JWT signature via cached JWKS, validate audience, check role
    AR->>AR: 7. Cache JWT keyed by hash(token) + scope
    AR->>C: 8. Response (or 401/403 if access insufficient)
```

**Legend:**

| Step | Description |
|------|-------------|
| **1-2** | The client sends credentials to the Artifact Registry. The registry extracts credentials and resolves the namespace from the request URL. For Docker clients, the initial unauthenticated request triggers a `401 WWW-Authenticate` challenge that directs the client to the Artifact Registry's own token endpoint (not directly to Rails), preserving OCI token auth compatibility. |
| **3-5** | The Artifact Registry proxies the token exchange with GitLab Rails on the client's behalf. Rails validates the credentials, checks organization membership, and determines the role depending on user permissions. The exchange always succeeds; insufficient permissions or missing entitlement result in a JWT with no role rather than an error. |
| **6-8** | The Artifact Registry verifies the JWT signature via cached JWKS, validates that the audience is `artifact_registry` (preventing replay of JWTs issued for other services), checks that the role is sufficient for the requested action, caches the JWT, and serves the response. |

#### Identity token exchange

The frontend runs on the GitLab monolith domain (e.g., `gitlab.com`). The Artifact Registry runs on a separate domain (e.g., `artifact-registry.gitlab.com`). The session cookie is bound to the monolith domain and is `HttpOnly`, so it cannot be sent cross-domain or read by JavaScript. The frontend needs a portable credential — the identity token — to authenticate with the Artifact Registry:

```mermaid
sequenceDiagram
    participant FE as Frontend (gitlab.com)
    participant AR as Artifact Registry (artifact-registry.gitlab.com)
    participant GR as GitLab Rails (gitlab.com)

    Note over FE,GR: Step 1: Obtain identity token (once per session)
    FE->>GR: GET /jwt/auth?service=artifact_registry&scope=o/<org_id>/token (session cookie)
    GR->>FE: Identity token (user identity only, longer TTL)

    Note over FE,AR: Step 2: Management API request
    FE->>AR: GET /v1/<namespace>/container/repositories/42 (Bearer <identity-token>)
    Note over AR: Resolve namespace, determine scope from request URL
    AR->>GR: GET /jwt/auth?service=artifact_registry&scope=<resource_scope> (Bearer <identity-token>)
    GR->>GR: Verify identity token, extract user, determine role
    GR->>AR: Scoped JWT with role
    Note over AR: Cache scoped JWT keyed by hash(identity-token) + scope
    AR->>FE: Response

    Note over FE,AR: Subsequent request (same scope) — cached
    FE->>AR: GET /v1/<namespace>/container/repositories/42/images (Bearer <identity-token>)
    Note over AR: Cached scoped JWT found for this hash(identity-token) + scope
    AR->>FE: Response
```

**Legend:**

| Step | Description |
|------|-------------|
| **Step 1** | The frontend calls `/jwt/auth` on the same domain (session cookie sent automatically) with an identity token scope. Rails returns an identity token — a JWT that carries the user's identity but no authorization information. It has a longer TTL (e.g., 1 hour). The frontend caches this token in memory. |
| **Step 2** | The frontend sends the identity token to the Artifact Registry with each API request. The AR resolves the namespace, determines the scope from the request URL, and performs a transparent exchange with Rails using the identity token as the credential. Rails verifies its own signature, extracts the user identity, and returns a scoped JWT with a role. The AR then evaluates authorization based on the role. |
| **Caching** | The AR caches the scoped JWT keyed by (hash(identity-token) + scope). Subsequent requests to the same scope skip the second exchange. When a cached scoped JWT expires (15 min), the AR performs a new transparent exchange using the identity token — invisible to the frontend. |

API clients (automation scripts, CI/CD pipelines) do not need identity tokens. They send credentials (PAT, access token, CI job token) directly to the Artifact Registry, which handles them through the transparent exchange.

### Scope Handling

Since all clients use transparent exchange, the Artifact Registry resolves the namespace from the request URL and constructs the scope when proxying to GitLab Rails. Two scope levels exist:

- `organization:<org_id>:<actions>` -- registry-level scope, used for operations that apply to the entire registry
- `repository:o/<org_id>/<repository_path>:<actions>` -- repository-level scope, used for operations on a specific repository

The identity token uses a dedicated scope format:

- `o/<org_id>/token` -- used to obtain an identity token from `/jwt/auth`

### Token Types

#### Accepted by `/jwt/auth` (input)

The following credential types are accepted by the JWT token exchange endpoint. All are validated through GitLab's existing token validation layer:

- **PATs and CI job tokens** resolve to a `User`. Organization membership is checked against the user.
<!-- TODO: link to ADR-021 once merged -->
- **Group/Project access tokens** resolve to a bot `User` with a specific access level on the dedicated group or project. The access level of the token on the dedicated entity directly determines the Artifact Registry role (see ADR-021: Authorization). This provides a clean mapping between GitLab's existing RBAC model and the Artifact Registry's permission model.
- **Session cookies** are sent automatically by the browser on same-domain requests to `/jwt/auth`. Used exclusively to obtain an identity token. Cannot cross domains.
- **Identity tokens** are JWTs previously issued by Rails that carry the user's identity. The Artifact Registry presents them to `/jwt/auth` during transparent exchange. Rails verifies its own signature and extracts the user identity.

#### Issued by `/jwt/auth` (output)

The endpoint returns one of two JWT types depending on the requested scope:

- **Scoped JWT** — issued for resource scopes (registry-level or repository-level). Carries the user's Artifact Registry role for the requested resource. Default TTL: 15 minutes. See [Scoped JWT Structure](#scoped-jwt-structure).
- **Identity token** — issued for the `o/<org_id>/token` scope. Used by the frontend as a portable credential to authenticate with the Artifact Registry. See [Identity Token](#identity-token).

### Signing Key

A dedicated RSA signing key per organization, stored encrypted in `Organizations::OrganizationSetting`, independent from the OpenID Connect (OIDC) and CI JWT signing keys. Independently rotatable per organization. Public keys exposed on an organization-scoped JWKS endpoint (`/o/<org-path>/oauth/discovery/keys`). The Artifact Registry fetches and caches the JWKS for each organization it serves. In a multi-tenant deployment, this means caching multiple organization public keys and refreshing them independently, which increases memory usage and the number of outbound requests to GitLab Rails compared to a single instance-wide key.

### Scoped JWT Structure

<!-- TODO: link to ADR-021 once merged -->
The scoped JWT includes standard claims and an Artifact Registry role. The role is derived by Rails from the user's access level on the shadow top-level group or project and other conditions such as organization ownership (see ADR-021: Authorization):

```json
{
  "iss": "gitlab.example.com",
  "aud": "artifact_registry",
  "sub": "username",
  "user_id": 42,
  "organization_id": 123,
  "scope": "repository:o/123/container/local/repo-a:pull",
  "role": "contributor"
}
```

The token validity is configurable through a new `artifact_registry_token_expire_delay` application setting.

### Identity Token

A JWT issued when the scope is `o/<org_id>/token`. It carries the user's identity but no authorization information:

```json
{
  "iss": "gitlab.example.com",
  "aud": "artifact_registry",
  "sub": "username",
  "user_id": 42,
  "organization_id": 123,
  "scope": "o/123/token"
}
```

- Carries no granted actions or access level — it is purely an identity token
- Longer TTL (e.g., 1 hour) since it carries no authorization information
- Used as a portable credential: the frontend sends it to the Artifact Registry, which performs a transparent exchange to obtain a scoped JWT for the specific resource
- Rails validates the identity token by verifying its own signature and extracting the user identity
- When the identity token expires, the Artifact Registry returns 401 and the frontend re-obtains one via its session cookie

### JWT Caching

The Artifact Registry caches scoped JWTs keyed by a hash of the incoming credential and the scope to avoid hitting `/jwt/auth` on every request. Credentials are never stored in plaintext — only their hash is used as a cache key. The cache auto-expires with the token lifetime, ensuring expired credentials trigger a fresh exchange and cache space does not grow unbounded.

Examples:

- A Maven client authenticates with a PAT to download from repository A. The AR exchanges the PAT for a scoped JWT and caches it under `(hash(PAT), repository:o/1/maven/local/repo-a:pull)`. Subsequent downloads from repository A reuse the cached JWT. A request to repository B triggers a new exchange and a separate cache entry.
- The frontend sends its identity token (the JWT obtained from Rails in step 1) to list images in a container repository. The AR exchanges it for a scoped JWT and caches it under `(hash(identity-token-JWT), repository:o/1/container/local/repo-c:pull)`. A follow-up request to the same repository reuses the cached JWT. A request to a different repository triggers a new exchange.
- When a cached scoped JWT expires (15 min), the next request with the same credential and scope triggers a fresh exchange.

### Instance-Level Entitlement

| Enforcement Point | Where | Mechanism | Purpose |
|---|---|---|---|
| Scope determination | GitLab Rails | Add-on check during JWT scope resolution | Instances without the Artifact Registry add-on receive JWTs with no role |

Following the same pattern as the [Container Registry authentication service](https://gitlab.com/gitlab-org/gitlab/-/blob/master/app/services/auth/container_registry_authentication_service.rb), the JWT exchange always succeeds and returns a signed token. Permission and membership failures result in a token with no role rather than an authentication error. The Artifact Registry enforces access based on the role present in the JWT.

### Transport Security

The Artifact Registry proxies client credentials to GitLab Rails' `/jwt/auth` endpoint. This communication must be secured to prevent credential interception, as leaking these credentials poses a supply chain security risk. Mutual TLS (mTLS) between the Artifact Registry and GitLab Rails is required so that both sides authenticate each other. The specifics of the implementation (dedicated internal endpoint, infrastructure-level enforcement) will be discussed with the Infrastructure team before implementation.

## Consequences

### Positive

1. **Reuses proven infrastructure**: The JWT token exchange endpoint, token validation layer, and JWKS endpoint are battle-tested by the Container Registry and Dependency Proxy
1. **Minimal GitLab Rails changes**: Adding a new service audience to an existing controller, not building a new authentication system
1. **Consistent authentication experience**: PATs, access tokens, and CI job tokens work the same way they do for other GitLab services
1. **Clean access level mapping**: Group/project access tokens have explicit access levels on the dedicated entities, providing a direct and auditable mapping to Artifact Registry roles
1. **Single exchange pattern**: All clients use transparent exchange through the Artifact Registry. This simplifies the architecture and allows the Artifact Registry to handle namespace resolution, scope construction, and caching uniformly
1. **Cross-domain frontend support**: The identity token pattern solves the cross-domain authentication challenge without compromising security (no session cookie sharing, no `HttpOnly` bypass)

### Negative

1. **Dependency on GitLab Rails for authentication**: Every new session requires a round-trip to `/jwt/auth`. If GitLab Rails is down, no new JWTs can be issued (existing cached JWTs continue to work until expiry)
<!-- TODO: link to ADR-021 once merged -->
1. **Access token management**: Group/project access tokens must be created on the dedicated group or project managed by the Artifact Registry authorization model (see ADR-021: Authorization), not on regular GitLab projects. Since these are standard GitLab access tokens on the shadow entities, management is straightforward through existing API

### Mitigations

- **JWT caching**: Reduces load on `/jwt/auth` by caching tokens for their full lifetime, critical for Maven/npm dependency resolution which triggers many requests in bursts
- **15-minute token lifetime**: Limits exposure window while reducing exchange frequency
- **Identity token caching**: The longer TTL on identity tokens (1 hour) and scoped JWT caching on the Artifact Registry side mean the two-step exchange only incurs extra cost on the first request per scope

## Future alternatives

### GitLab Adaptive Trust Environment (GATE)

There are ongoing efforts to refactor the authentication architecture and centralize it (related [epic](https://gitlab.com/groups/gitlab-org/-/work_items/17711)). Along with service-oriented architecture, these efforts will provide authentication and authorization primitives that can be used by the Artifact Registry.

As the Artifact Registry timeline is not compatible with the timeline of these efforts, we need to use a different approach. However, once the centralized authentication platform materializes, the Artifact Registry authentication should migrate to it.

## References

- [Authentication Investigation](https://gitlab.com/gitlab-org/gitlab/-/issues/589257#note_3081520361)
- [ADR-001: Organizations as Anchor Point](001_organizations_as_anchor_point.md)
<!-- TODO: link to ADR-021 once merged -->
- ADR-021: Authorization
<!-- TODO: link to ADR-022 once merged -->
- ADR-022: Namespace Decoupling
- [Container Registry Token Authentication](https://docs.docker.com/registry/spec/auth/token/)
- [OCI Distribution Spec - Authentication](https://github.com/opencontainers/distribution-spec/blob/main/spec.md#authentication)
