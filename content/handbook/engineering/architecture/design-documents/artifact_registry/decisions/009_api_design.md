---
title: "Artifact Registry ADR 009: API Design"
owning-stage: "~devops::package"
description: "Decision on the API endpoints organization for the registry"
toc_hide: true
---

## Context

The Artifact Registry requires a comprehensive API design with the following constraints:

1. **Two API categories**: Management APIs to interact with registry concepts, and Artifact Management Client APIs that follow strict specifications to be used by specific clients.
2. **Follow the database data organization**: The API endpoints are organized by artifact format, matching the database schema <!-- (see [ADR-007](007_database_schema.md)) --> where repositories have format-specific tables and fields. This one-to-one mapping simplifies implementation by avoiding complex multi-format abstractions and enables format-specific optimizations.

The Artifact Registry is scoped to Organizations (see [ADR-001](001_organizations_as_anchor_point.md) for rationale) through an immutable, customer-chosen slug ([ADR-022](022_namespace_decoupling.md)) that appears in all URLs. All endpoints include the `/:slug` path segment after the API version prefix (or protocol prefix for client APIs), scoping every request to a specific slug. The slug provides stable [Cells](../../cells/) routing via the topology service without depending on organization path resolution.

The Artifact Registry is served on a dedicated domain (for example, `artifact-registry.gitlab.com`), separate from the main GitLab application domain. This drastically improves our security posture against [XSS](https://owasp.org/www-community/attacks/xss/) and [SSRF](https://owasp.org/www-community/attacks/Server_Side_Request_Forgery) vulnerabilities by isolating the registry from the main application's cookies, credentials, and internal network context.

### Versioning

The Artifact Registry runs on a dedicated domain, so the `/api/v4` prefix used in the GitLab Rails monolith does not apply. The monolith uses `/api/v4` to separate API routes from web UI routes on the same domain and to reflect its API version lineage (v3 to v4). Neither concern exists for a standalone service.

Management API routes use an `/api/v1` path-based version prefix. The `/api/` prefix separates management routes from protocol-specific client routes on the same domain, preventing namespace collisions if the management API version is ever bumped (e.g., OCI mandates `/v2/`, so a bare `/v2` management prefix would collide). This is consistent with industry practice. Path-based versioning keeps the version visible in URLs, logs, and routing rules without requiring header inspection.

Client APIs do not use a version prefix. Protocol-specific versioning is handled by the clients themselves if necessary (e.g., OCI mandates `/v2/`). This keeps client-configured URLs as short as possible.

### API Classification

The API surface is divided into two distinct categories which have different rules:

1. **Management APIs**: REST and GraphQL APIs for CRUD operations on registry concepts (repositories, artifacts, policies, etc.)
   - Authentication: GitLab's standard REST/GraphQL authentication
   - Purpose: UI, automation scripts, administrative tools
   - Format: JSON responses with standard GitLab API patterns
   - Pagination: All list endpoints are paginated, preferably using a keyset pagination strategy

2. **Artifact Management Client APIs**: Protocol-specific APIs implementing industry-standard specifications
   - Authentication: Protocol-specific (Bearer tokens for OCI, Basic auth for Maven, etc.)
   - Purpose: Native client compatibility (`docker`, `npm`, `mvn` commands)
   - Format: Protocol-specific responses (OCI Distribution Spec, Maven Repository Layout, NPM Registry API)

This is also true for both repository types: local and virtual. Thus, in total, we have four sets of API endpoints.

This ADR covers only the public-facing endpoints. Inter-service communication (e.g., between the Rails monolith and the Artifact Registry) will be addressed in a separate ADR.

Most routes are dedicated to a specific format, allowing higher flexibility in endpoints organization and customization of the returned structure.

### URL Structure Design

All Management API routes follow this principle: **routes will not go deeper than 2 conceptual levels**. The `/api/v1/:slug` prefix is mandatory for all routes and is not counted as a conceptual level.

This means that if the URL uses a uniquely identifiable concept (such as `:repository_id_or_name`, `:rule_id`, `:package_id` or `:image_id`), then that route is a standalone one rather than a deeply nested route — it still includes the mandatory prefix. This design choice aims to achieve the shortest possible URLs while maintaining good readability. Repository endpoints accept either a numeric ID or a unique repository name as the `:repository_id_or_name` parameter implies.

For example:

- Reading a list of container repositories: `GET /api/v1/:slug/container/repositories`
- Creating a new container repository: `POST /api/v1/:slug/container/repositories`
- Reading/updating/deleting a container repository: `GET/PATCH/DELETE /api/v1/:slug/container/repositories/:repository_id_or_name` (top-level route using the target concept identifier)

### Repository Name Immutability

Repository names are set at creation time and cannot be changed. Repository descriptions remain mutable. This prevents broken client configurations, authorization bypass through name reclaim, and silent misrouting. It also enables name-based URLs (see [below](#human-friendly-urls)) and simplifies authorization rules.

This is consistent with industry practice. See [gitlab-org/gitlab#592582](https://gitlab.com/gitlab-org/gitlab/-/issues/592582) for more details.

### Human-Friendly URLs

Repository endpoints accept either a numeric ID or a unique name as the identifier. Repository names must be unique within their type (local or virtual) and format, scoped to the slug. Name immutability (see [above](#repository-name-immutability)) makes name-based URLs safe as stable path segments. Slugs are immutable ([ADR-022](022_namespace_decoupling.md)), so every segment in a URL path is human-readable and permanently stable.

## API Organization

### Management APIs

Management APIs use GitLab [REST API authentication](https://docs.gitlab.com/api/rest/authentication/).

**Note:** `:format` represents artifact format (`container`, `maven`, or `npm`).

**Repository Listing:**

- `GET /api/v1/:slug/repositories`                 - List all repositories (mixed types)
- `GET /api/v1/:slug/:format/repositories`         - List local repositories of a specific format
- `GET /api/v1/:slug/:format/virtual/repositories` - List virtual repositories of a specific format

**Statistics:**

- `GET /api/v1/:slug/statistics`         - Get aggregate storage and download statistics
- `GET /api/v1/:slug/:format/statistics` - Get storage and download statistics for a specific format

**Lifecycle Policies:**

- `GET    /api/v1/:slug/lifecycle_policy`         - Get the lifecycle policy
- `PATCH  /api/v1/:slug/lifecycle_policy`         - Update the lifecycle policy
- `GET    /api/v1/:slug/lifecycle_policy/rules`   - Get lifecycle policy rules
- `POST   /api/v1/:slug/lifecycle_policy/rules`   - Create a lifecycle policy rule
- `GET    /api/v1/:slug/lifecycle_rules/:rule_id` - Get a lifecycle policy rule
- `PATCH  /api/v1/:slug/lifecycle_rules/:rule_id` - Update a lifecycle policy rule
- `DELETE /api/v1/:slug/lifecycle_rules/:rule_id` - Delete a lifecycle policy rule

**Access Control:**

- `GET    /api/v1/:slug/access_rules`          - List access control rules
- `POST   /api/v1/:slug/access_rules`          - Create an access control rule
- `GET    /api/v1/:slug/access_rules/:rule_id` - Get an access control rule
- `PATCH  /api/v1/:slug/access_rules/:rule_id` - Update an access control rule
- `DELETE /api/v1/:slug/access_rules/:rule_id` - Delete an access control rule

#### Repositories level General APIs

In this section, `:repository_type` can be either `repositories` (for local repositories) or `virtual/repositories` (for virtual repositories).

**Repository Management:**

- `POST   /api/v1/:slug/:format/:repository_type`                                   - Create a repository
- `GET    /api/v1/:slug/:format/:repository_type/:repository_id_or_name`            - Get repository details
- `PATCH  /api/v1/:slug/:format/:repository_type/:repository_id_or_name`            - Update a repository
- `DELETE /api/v1/:slug/:format/:repository_type/:repository_id_or_name`            - Delete a repository
- `GET    /api/v1/:slug/:format/:repository_type/:repository_id_or_name/statistics` - Get repository storage and download statistics

**Virtual Repository - Upstream Listing:**

- `GET /api/v1/:slug/:format/virtual/upstreams`                                     - List all upstreams (remote and local). Returns a unified list with a `type` field distinguishing upstream types.
- `GET /api/v1/:slug/:format/virtual/repositories/:repository_id_or_name/upstreams` - List all upstreams (remote and local) for a virtual repository. Returns a unified list with a `type` field distinguishing upstream types.

**Remote Upstreams:**

- `POST   /api/v1/:slug/:format/virtual/remote_upstreams`                         - Create a remote upstream
- `GET    /api/v1/:slug/:format/virtual/remote_upstreams/:upstream_id`            - Get remote upstream details
- `GET    /api/v1/:slug/:format/virtual/remote_upstreams/:upstream_id/statistics` - Get remote upstream storage and download statistics
- `PATCH  /api/v1/:slug/:format/virtual/remote_upstreams/:upstream_id`            - Update a remote upstream
- `DELETE /api/v1/:slug/:format/virtual/remote_upstreams/:upstream_id`            - Delete a remote upstream
- `POST   /api/v1/:slug/:format/virtual/remote_upstreams/test`                    - Test connection to a remote upstream with provided parameters (URL, credentials)

**Local Upstreams:**

- `POST   /api/v1/:slug/:format/virtual/local_upstreams`                         - Create a local upstream
- `GET    /api/v1/:slug/:format/virtual/local_upstreams/:upstream_id`            - Get local upstream details
- `GET    /api/v1/:slug/:format/virtual/local_upstreams/:upstream_id/statistics` - Get local upstream storage and download statistics
- `PATCH  /api/v1/:slug/:format/virtual/local_upstreams/:upstream_id`            - Update a local upstream
- `DELETE /api/v1/:slug/:format/virtual/local_upstreams/:upstream_id`            - Delete a local upstream

**Repository-Upstream Association:**

- `POST   /api/v1/:slug/:format/virtual/repository_upstreams`     - Associate an upstream with a virtual repository. Accepts either `remote_upstream_id` or `local_upstream_id` (mutually exclusive).
- `PATCH  /api/v1/:slug/:format/virtual/repository_upstreams/:id` - Update association position. Only the `position` field can be updated.
- `DELETE /api/v1/:slug/:format/virtual/repository_upstreams/:id` - Disassociate an upstream from a virtual repository

**Remote Upstream Cache Entries:**

- `GET    /api/v1/:slug/:format/virtual/remote_upstreams/:upstream_id/cache_entries`                 - List cache entries for a remote upstream
- `DELETE /api/v1/:slug/:format/virtual/remote_upstreams/:upstream_id/cache_entries/:cache_entry_id` - Delete a specific cache entry
- `DELETE /api/v1/:slug/:format/virtual/remote_upstreams/:upstream_id/cache`                         - Delete all cache entries for a remote upstream

**Repository/Virtual Repository - Lifecycle Policies:**

- `GET    /api/v1/:slug/:format/:repository_type/:repository_id_or_name/lifecycle_policy`       - Get the lifecycle policy for the repository
- `PATCH  /api/v1/:slug/:format/:repository_type/:repository_id_or_name/lifecycle_policy`       - Update the lifecycle policy for the repository
- `GET    /api/v1/:slug/:format/:repository_type/:repository_id_or_name/lifecycle_policy/rules` - Get the lifecycle policy rules for the repository
- `POST   /api/v1/:slug/:format/:repository_type/:repository_id_or_name/lifecycle_policy/rules` - Create a lifecycle policy rule for the repository
- `GET    /api/v1/:slug/:format/lifecycle_rules/:rule_id`                                       - Get a lifecycle policy rule
- `PATCH  /api/v1/:slug/:format/lifecycle_rules/:rule_id`                                       - Update a lifecycle policy rule
- `DELETE /api/v1/:slug/:format/lifecycle_rules/:rule_id`                                       - Delete a lifecycle policy rule

**Repository/Virtual Repository - Access Control:**

- `GET    /api/v1/:slug/:format/:repository_type/:repository_id_or_name/access_rules` - List access control rules for the repository
- `POST   /api/v1/:slug/:format/:repository_type/:repository_id_or_name/access_rules` - Create an access control rule for the repository
- `GET    /api/v1/:slug/:format/access_rules/:rule_id`                                - Get an access control rule
- `PATCH  /api/v1/:slug/:format/access_rules/:rule_id`                                - Update an access control rule
- `DELETE /api/v1/:slug/:format/access_rules/:rule_id`                                - Delete an access control rule

#### Repositories level Format specific APIs

**Container-specific - Images:**

For container repositories, artifacts are called "images":

- `GET    /api/v1/:slug/container/repositories/:repository_id_or_name/images` - List images in a container repository
- `GET    /api/v1/:slug/container/images/:image_id`                           - Get image details, including the list of manifests and the list of blobs
- `GET    /api/v1/:slug/container/images/:image_id/statistics`                - Get image storage, usage, and download statistics
- `DELETE /api/v1/:slug/container/images/:image_id`                           - Delete an image (soft or hard delete)
- `DELETE /api/v1/:slug/container/images`                                     - Delete images in bulk
- `PATCH  /api/v1/:slug/container/images/:image_id/quarantine`                - Quarantine the given image

**Container-specific - Image Tags:**

- `GET    /api/v1/:slug/container/images/:image_id/tag/:tag/statistics` - Get tag storage, usage, and download statistics
- `DELETE /api/v1/:slug/container/images/:image_id/tag/:tag`            - Delete an image tag
- `DELETE /api/v1/:slug/container/images/:image_id/tags`                - Delete a set of image tags

**Maven/NPM-specific - Packages:**

- `GET    /api/v1/:slug/:format/repositories/:repository_id_or_name/packages` - List packages in a repository
- `GET    /api/v1/:slug/:format/packages/:package_id`                         - Get package details
- `GET    /api/v1/:slug/:format/packages/:package_id/statistics`              - Get package storage, usage, and download statistics
- `DELETE /api/v1/:slug/:format/packages/:package_id`                         - Delete a package (soft or hard delete)
- `DELETE /api/v1/:slug/:format/packages`                                     - Delete packages in bulk
- `PATCH  /api/v1/:slug/:format/packages/:package_id/quarantine`              - Quarantine the given package
- `GET    /api/v1/:slug/:format/packages/:package_id/versions`                - List versions for the given package

**Maven/NPM-specific - Package Versions:**

- `GET    /api/v1/:slug/:format/versions/:version_id`            - Get version details
- `GET    /api/v1/:slug/:format/versions/:version_id/statistics` - Get package version storage, usage, and download statistics
- `DELETE /api/v1/:slug/:format/versions/:version_id`            - Delete a version (soft or hard delete)
- `DELETE /api/v1/:slug/:format/versions`                        - Delete versions in bulk
- `GET    /api/v1/:slug/:format/versions/:version_id/files`      - List files for the given version

**NPM-specific - Distribution Tags:**

- `GET    /api/v1/:slug/npm/packages/:package_id/tags` - List tags for the given package
- `GET    /api/v1/:slug/npm/tags/:tag_id`              - Get tag details
- `GET    /api/v1/:slug/npm/tags/:tag_id/statistics`   - Get tag storage, usage, and download statistics
- `DELETE /api/v1/:slug/npm/tags/:tag_id`              - Delete a tag

**Maven/NPM-specific - Package Files:**

- `GET    /api/v1/:slug/:format/files/:file_id`          - Get file details
- `GET    /api/v1/:slug/:format/files/:file_id/download` - Download a file
- `DELETE /api/v1/:slug/:format/files/:file_id`          - Delete a file (soft or hard delete)
- `DELETE /api/v1/:slug/:format/files`                   - Delete files in bulk

### Artifact Management Client APIs

#### Container

Implements [OCI Distribution Spec v1.1](https://github.com/opencontainers/distribution-spec/blob/main/spec.md). Authentication: [Bearer token](https://docs.docker.com/reference/api/registry/auth/).

- `GET    /v2/`                                                  - Check API version and registry implementation (OCI-mandated, not scoped to a slug)
- `GET    /v2/:slug/:name/manifests/:reference`                  - Get manifest (reference can be tag or digest)
- `HEAD   /v2/:slug/:name/manifests/:reference`                  - Check manifest existence
- `PUT    /v2/:slug/:name/manifests/:reference`                  - Upload manifest
- `DELETE /v2/:slug/:name/manifests/:reference`                  - Delete manifest (by digest or tag reference)
- `DELETE /v2/:slug/:name/manifests/:tag`                        - Delete a specific tag
- `GET    /v2/:slug/:name/blobs/:digest`                         - Download blob
- `HEAD   /v2/:slug/:name/blobs/:digest`                         - Check blob existence
- `DELETE /v2/:slug/:name/blobs/:digest`                         - Delete blob
- `POST   /v2/:slug/:name/blobs/uploads/`                        - Initiate blob upload
- `PATCH  /v2/:slug/:name/blobs/uploads/:uuid`                   - Upload blob chunk
- `GET    /v2/:slug/:name/blobs/uploads/:uuid`                   - Get blob upload status (for resumable uploads)
- `PUT    /v2/:slug/:name/blobs/uploads/:uuid?digest=:digest`    - Complete blob upload
- `DELETE /v2/:slug/:name/blobs/uploads/:uuid`                   - Cancel blob upload
- `POST   /v2/:slug/:name/blobs/uploads/?digest=:digest`         - Upload complete blob in single request
- `GET    /v2/:slug/:name/tags/list`                             - List all tags in repository
- `GET    /v2/:slug/:name/tags/list?n=100&last=tag_name`         - Paginated tag listing
- `GET    /v2/:slug/:name/referrers/:digest`                     - List artifacts/attestations referencing a manifest
- `GET    /v2/:slug/:name/referrers/:digest?artifactType=<type>` - Filter referrers by artifact type

Parameter `:name` can have two formats:

- `repositories/:repository_id_or_name/:image_name` to interact with objects from a container repository.
- `virtual/repositories/:repository_id_or_name/:image_name` to interact with objects from a container virtual repository.

**Note:** The OCI-mandated `GET /v2/` endpoint does not include a `/:slug` prefix, which means the [Cells](../../cells/) router cannot determine which Cell should handle the request from the path alone. Following the same approach as the [Container Registry Routing Service](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/14825), unauthenticated `GET /v2/` requests are routed to any Cell (any Cell can respond with the `401` challenge), and subsequent authenticated requests are routed using the slug embedded in the JWT token. `GET /v2/_catalog` (Docker Registry HTTP API V2) is not part of the OCI Distribution Spec and will not be implemented.

##### Client configuration example

Pulling an image from a container repository named `my-repo` with image name `my-app` and tag `latest`, with slug `acme-engineering`:

```shell
docker pull artifact-registry.gitlab.com/acme-engineering/repositories/my-repo/my-app:latest
```

#### Maven

Implements [Maven Repository Layout](https://maven.apache.org/repositories/layout.html). Authentication: Basic auth or custom HTTP headers.

- `GET /:slug/maven/:repository_id_or_name/*path/:file_name`         - Download a package file from a Maven repository
- `PUT /:slug/maven/:repository_id_or_name/*path/:file_name`         - Upload a package file to a Maven repository
- `GET /:slug/maven/virtual/:repository_id_or_name/*path/:file_name` - Download a package file from a Maven virtual repository

##### Client configuration example

Configuring a Maven repository named `my-repo` with slug `acme-engineering` as a dependency source in `settings.xml`:

```xml
<settings>
  <servers>
    <server>
      <id>artifact-registry</id>
      <configuration>
        <httpHeaders>
          <property>
            <name>Private-Token</name>
            <value>${GITLAB_TOKEN}</value>
          </property>
        </httpHeaders>
      </configuration>
    </server>
  </servers>
  <profiles>
    <profile>
      <id>artifact-registry</id>
      <repositories>
        <repository>
          <id>artifact-registry</id>
          <url>https://artifact-registry.gitlab.com/acme-engineering/maven/my-repo</url>
        </repository>
      </repositories>
    </profile>
  </profiles>
  <activeProfiles>
    <activeProfile>artifact-registry</activeProfile>
  </activeProfiles>
</settings>
```

#### NPM

Implements [NPM Registry API](https://github.com/npm/registry/blob/main/docs/REGISTRY-API.md). Authentication: Bearer token.

For NPM repositories:

- `GET    /:slug/npm/:repository_id_or_name/:package_name`                          - Get package metadata
- `PUT    /:slug/npm/:repository_id_or_name/:package_name`                          - Publish a package
- `GET    /:slug/npm/:repository_id_or_name/:package_name/-/:file_name`             - Download a package file
- `GET    /:slug/npm/:repository_id_or_name/-/package/:package_name/dist-tags`      - List dist-tags for a package
- `PUT    /:slug/npm/:repository_id_or_name/-/package/:package_name/dist-tags/:tag` - Create or update a dist-tag
- `DELETE /:slug/npm/:repository_id_or_name/-/package/:package_name/dist-tags/:tag` - Delete a dist-tag
- `GET    /:slug/npm/:repository_id_or_name/-/v1/security/audits/quick`             - Quick security audit
- `POST   /:slug/npm/:repository_id_or_name/-/npm/v1/security/advisories/bulk`      - Bulk security advisories

For NPM virtual repositories:

- `GET /:slug/npm/virtual/:repository_id_or_name/:package_name`                     - Get package metadata
- `GET /:slug/npm/virtual/:repository_id_or_name/:package_name/-/:file_name`        - Download a package file
- `GET /:slug/npm/virtual/:repository_id_or_name/-/package/:package_name/dist-tags` - List dist-tags for a package
- `GET /:slug/npm/virtual/:repository_id_or_name/-/v1/security/audits/quick`        - Quick security audit

##### Client configuration example

Configuring an NPM repository named `my-repo` with slug `acme-engineering` as a dependency source in `.npmrc`:

```ini
@my-scope:registry=https://artifact-registry.gitlab.com/acme-engineering/npm/my-repo/
//artifact-registry.gitlab.com/acme-engineering/npm/my-repo/:_authToken=${GITLAB_TOKEN}
```

## Consequences

### Positive

- **Clear separation of concerns**: Management APIs and Client APIs have distinct purposes, authentication mechanisms, and target audiences, reducing confusion and enabling independent evolution
- **Consistent, short URL patterns**: The 2-level depth rule ensures predictable, easy-to-learn URL structures across all artifact types, and top-level routes for identifiable resources avoid deeply nested paths like `/:format/repositories/:repo_id/packages/:package_id/versions/:version_id`
- **Permanently stable, human-readable URLs**: Slugs and repository names are both immutable, so every URL path segment is human-readable and never changes. No numeric IDs appear in any client-facing URL
- **Future extensibility**: The design pattern easily accommodates additional package formats (PyPI, NuGet, Helm, etc.) without architectural changes. Management and Client APIs can evolve independently based on their respective requirements

### Negative

- **Repository name immutability limits flexibility**: A typo or organizational rename requires creating a new repository and migrating artifacts rather than simply renaming
- **Format-specific API surface**: Dedicating endpoints per format means some duplication across formats and no unified cross-format operations for management tasks

## Open Questions

1. **Mixed-format artifact listing**: Should the API support listing artifacts of all types in a unified view? Current design uses format-specific endpoints (`/api/v1/:slug/:format/repositories`), but a unified listing could simplify UI implementation for cross-format views.

## References

- [ADR-001: Organizations as Anchor Point](001_organizations_as_anchor_point.md)
- [ADR-022: Namespace Decoupling](022_namespace_decoupling.md)
- [Cells Architecture](../../cells/)
- [Container Registry Routing Service (Cells)](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/14825)
- [GitLab REST API Authentication](https://docs.gitlab.com/api/rest/authentication/)
- [OCI Distribution Spec v1.1](https://github.com/opencontainers/distribution-spec/blob/main/spec.md)
- [Docker Registry Bearer Token Authentication](https://docs.docker.com/reference/api/registry/auth/)
- [Maven Repository Layout](https://maven.apache.org/repositories/layout.html)
- [NPM Registry API](https://github.com/npm/registry/blob/main/docs/REGISTRY-API.md)
- [Repository Name Immutability Proposal](https://gitlab.com/gitlab-org/gitlab/-/issues/592582)
