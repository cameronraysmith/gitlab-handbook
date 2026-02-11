---
title: CI Job Telemetry Reporting
status: proposed
creation-date: "2026-01-20"
authors: [ "@pedropombeiro" ]
coaches: [ "@fabiopitino" ]
dris: [ "@rutshah", "@golnazs" ]
owning-stage: "~devops::verify"
participating-stages: [ ~"devops::developer experience", ~"devops::analytics" ]
toc_hide: true
---

{{< engineering/design-document-header >}}

## Summary

This design document proposes implementing a dedicated endpoint for GitLab Runner to report
CI job telemetry metrics directly to GitLab.
When operating complex CI/CD pipelines at scale, teams need visibility into system-level metrics such as
Docker image pull times, Git operation durations, cache hit/miss rates, and artifact upload/download times.
No robust solution exists today - existing ad-hoc instrumentation runs from jobs, is brittle to maintain,
and cannot capture operations that happen after the `after_script` block.

The proposed solution introduces a telemetry infrastructure where multiple sources can contribute spans for the same job:

1. **Rails**: Job lifecycle spans (full lifecycle from created, queue time, wrap-up processing)
1. **Job Router**: Scheduling and routing metrics (pending→accepted, admission control)
1. **Runner**: Execution-level metrics (CI Functions, resource operations)

Telemetry is streamed in real-time through gRPC to the Data Insights Platform through KAS,
which acts as a proxy to the OTEL Ingester.
See [Open Question: Job Router telemetry](#open-questions) for Job Router integration details.
CI Functions are the unified abstraction for all timed operations within a job, encompassing:

- Traditional job sections (`prepare`, `script`, `after_script`)
- Built-in operations (image pull, cache restore, artifact upload)
- [CI Functions](https://docs.gitlab.com/ci/steps/) as the platform adopts the new declarative model

This telemetry system captures timing and metadata for any CI Function type,
providing a foundation for comprehensive CI/CD observability regardless of how jobs are defined.

## Key Dependencies

This section summarizes the components required for CI Job Telemetry and their current status.

### Component availability

| Component | Owner | Status | Timeline | Notes |
|-----------|-------|--------|----------|-------|
| Runner instrumentation | Runner Core | [Not started](https://gitlab.com/groups/gitlab-org/-/epics/20633) | TBD (MVC blocker) | Collects and streams telemetry spans |
| Rails auth endpoint | CI Platform | [Not started](https://gitlab.com/gitlab-org/gitlab/-/issues/589219) | ~1 week (MVC blocker) | Internal endpoint for KAS to validate tokens |
| KAS telemetry proxy | Runner Core | [Needs development](https://gitlab.com/groups/gitlab-org/-/epics/20830) | TBD (MVC blocker) | Receives telemetry from Runner, forwards to DIP |
| OTEL Ingester | Platform Insights | [Needs development](https://gitlab.com/gitlab-org/analytics-section/platform-insights/core/-/issues/124) | ~3 weeks from prioritization | Receives telemetry from KAS |
| CI Telemetry Exporter | Platform Insights | [Not started](https://gitlab.com/groups/gitlab-org/-/epics/20635) | ~3 weeks from prioritization | Transforms OTLP to ClickHouse ([billing exporter pattern](https://gitlab.com/gitlab-org/analytics-section/platform-insights/core/-/tree/main/pkg/snowplow/exporter/billing)) |
| Company-wide DIP instance | Platform Insights | Needs enablement | ~3 weeks from prioritization | Enable for CI telemetry ([Proposal MR](https://gitlab.com/gitlab-com/gl-infra/readiness/-/merge_requests/248)) |
| Data Insights Platform (DIP) | Platform Insights | Production-ready | <ul><li>GitLab.com: Available</li><li>SM: TBD (tentatively FY27)</li></ul> | Underlying platform (powers Usage Billing) |

### MVC timeline constraints

- **Target**: GitLab.com private runners building `gitlab-org` projects only (Customer 0 use case)
- **Blocking dependencies**:
  - [Platform Insights DIP development](https://gitlab.com/gitlab-org/analytics-section/platform-insights/core/-/issues/124) (~3 weeks from prioritization)
  - KAS telemetry proxy implementation (Runner Core team)
- **Post-MVC**: Expand to all GitLab.com runners, then self-managed runners on GitLab.com, then Self-Managed (depends on [OAK](/handbook/engineering/architecture/design-documents/selfmanaged_segmentation/)) and Dedicated (requires GET/Instrumentor integration)

See [Cross-Team Dependencies](#cross-team-dependencies) for detailed breakdown and [Phase 4](#phase-4-self-managed-and-dedicated-deployment) for Self-Managed/Dedicated deployment approach.

## Motivation

When operating complex CI/CD pipelines at scale, teams need to track not just pipeline and job runtimes,
but also detailed metrics for the individual **CI Functions** that comprise each job:

- **Prepare functions**: Docker image pull times, executor preparation duration
- **Git functions**: Clone/fetch times, operation types, and parameters used
- **Cache functions**: Hit/miss rates, download/upload times
- **Artifact functions**: Upload/download durations and sizes
- **Script functions**: User-defined script execution (`script`, `before_script`, `after_script` blocks)
- **CI Functions**: Individual functions as jobs migrate to the declarative model

These metrics help identify problems early and assess impact without manually diving into separate job logs.

### Customer verbatim

1. "To analyze a specific job, some more detailed information would be required for the job in addition to the pipeline.
   The following parameters would help here: Duration (split into the sections of the log to identify
   the possible bottlenecks, and with the custom collapsible sections,
   it is possible to split the job into separate steps to analyze)" - [Epic #11835](https://gitlab.com/groups/gitlab-org/-/epics/11835#note_1631621923)

1. Users can only see what's happening at the application layer through job logs.
   To locate root causes, users need to correlate GitLab job-level data with runner and infrastructure-level
   information at the same moment.

### Goals

- Enable GitLab Runner to report structured telemetry data for each CI Function executed during a job
- Design a flexible schema that supports both current job stages and the CI Functions model
- Store telemetry in ClickHouse for efficient querying and trend analysis
- Provide the DevExp team (as Customer 0) with data to build Grafana dashboards
- Enable automated alerting when metrics deviate from baselines or show degradation trends
  (for example, cache hit rate drops, artifact upload times increase)
- Enable users and AI agents to identify optimization opportunities:
  - Pipeline bottlenecks and hotspots
  - Work parallelization opportunities
  - Job wait time reduction
  - Cache hit rate improvements
  - Job runtime cost reduction (CI minutes, cloud costs)
  - Overall pipeline duration reduction

### Non-Goals

- **User-level telemetry**: Custom metrics from arbitrary user scripts (test coverage, custom timings) are out of scope
  and partially addressed by the existing [`metrics_reports` feature](https://docs.gitlab.com/ci/testing/metrics_reports/).
  This is distinct from CI Function telemetry, which uses structured APIs provided by the step-runner.
- **In-product visualization**: Initial delivery focuses on data collection; UI dashboards in GitLab are post-MVC scope

## Proposal

Implement a gRPC streaming endpoint for real-time telemetry submission using **OpenTelemetry Protocol (OTLP)**.
Each CI Function is represented as a span with the job as the parent span.
Spans are streamed as state transitions occur, enabling:

- **Real-time visibility**: See job progress as it happens, not just after completion
- **Long-running job support**: No need to wait for job completion to analyze performance
- **Multi-source telemetry**: Job Router (KAS) and Runner stream spans independently to DIP

**Why a dedicated endpoint** (vs. parsing trace logs):

1. **Simplicity**: A dedicated endpoint is straightforward to implement and maintain
1. **Performance**: Avoids the computational cost of parsing potentially large job logs
1. **Reliability**: Structured data is less prone to parsing errors than log text
1. **Flexibility**: Allows the Runner to report metrics not present in logs (for example, internal timing data)
1. **Standards support**: Enables use of industry-standard protocols (OTLP) that would be impractical to embed in log streams

**Why OTLP** (vs. custom JSON):

1. **Industry standard**: OpenTelemetry is the widely-adopted standard for observability data
1. **Span hierarchy**: CI Functions naturally map to child spans under a job parent span
1. **Library support**: Go has mature OTLP support for Runner; existing OTEL Ingester handles server-side processing
1. **Future integration**: Enables potential integration with GitLab Observability (SigNoz) and external platforms
1. **Semantic conventions**: Rich, standardized attributes for CI/CD telemetry

### High-level architecture

The telemetry pipeline uses the [Data Insights Platform](/handbook/engineering/architecture/design-documents/data_insights_platform/)
to ingest OTLP data and write directly to ClickHouse, bypassing PostgreSQL staging.

```mermaid
sequenceDiagram
    box rgba(255, 180, 130, 0.5) Telemetry Sources
        participant Runner as GitLab Runner
        participant KAS as KAS (Job Router + Telemetry Proxy)
    end
    box rgba(130, 200, 200, 0.5) Data Insights Platform
        participant Ingester as OTEL Ingester
        participant NATS as NATS
        participant Exporter as CI Telemetry Exporter
    end
    box rgba(130, 180, 255, 0.5) Storage
        participant CH as ClickHouse
    end

    Note over KAS,Ingester: Job Router streams directly to DIP (Phase 2)
    KAS->>Ingester: gRPC stream: job_pending span
    Ingester->>NATS: Publish event
    KAS->>Ingester: gRPC stream: job_routing span
    KAS->>Ingester: gRPC stream: job_admitted span
    KAS->>Ingester: gRPC stream: job_assigned span
    KAS->>Ingester: gRPC stream: job_running span

    Note over Runner,KAS: Runner streams via KAS proxy (MVC)
    Runner->>KAS: gRPC stream: job_execution span (start)
    KAS->>Ingester: Forward OTLP
    Runner->>KAS: gRPC stream: prepare_executor span
    Runner->>KAS: gRPC stream: pull_image span
    Runner->>KAS: gRPC stream: get_sources span
    Runner->>KAS: gRPC stream: ... more spans
    Runner->>KAS: gRPC stream: job_execution span (end)
    KAS->>Ingester: Forward OTLP

    Note over NATS,CH: Async processing (continuous)
    NATS->>Exporter: Consume OTLP events
    Exporter->>Exporter: Transform OTLP spans to ClickHouse rows
    Exporter->>CH: Insert into ci_job_telemetry_spans
```

**Note on KAS roles**: KAS (Kubernetes Agent Server) serves two distinct roles in this architecture:

- **Telemetry proxy** (MVC): KAS proxies telemetry from Runners to DIP, handling authentication
  and forwarding OTLP spans. This leverages KAS's existing WebSocket encapsulation for gRPC traffic
  and keeps DIP decoupled from the CI/CD domain.
- **Job Router module** (Phase 2): A component within KAS that emits telemetry spans about job routing
  (pending → routing → admitted → assigned → running). Job Router has direct network access to DIP
  since it runs within GitLab infrastructure.

**Why gRPC streaming**:

- **Real-time collection**: Spans submitted as they complete, not batched at job end
- **Job Router alignment**: KAS uses gRPC for Runner communication; telemetry follows the same pattern
- **Long-running jobs**: No need to accumulate spans in memory for hours-long jobs
- **Efficient**: Persistent connection avoids per-request overhead

**Telemetry routing**:

All Runner telemetry flows through KAS as a proxy to DIP. This design provides:

- **Single integration point**: Runner already communicates with KAS for job routing; telemetry follows the same path
- **gRPC subpath compatibility**: KAS handles WebSocket encapsulation for subpath installations
- **Authentication centralization**: KAS validates runner/job tokens, forwarding to DIP as a trusted source
- **DIP decoupling**: DIP remains decoupled from the CI/CD domain - no Runner token validation needed in DIP

The Runner determines whether telemetry is enabled based on feature flags returned in the job payload.
KAS handles authentication (job token + runner token validation) and forwards authenticated OTLP spans to DIP.

**Why KAS as proxy** (vs. Workhorse or direct to DIP):

- **gRPC subpath compatibility**: gRPC clients cannot prepend a subpath to the service path (for example, `/gitlab/a.b.c.Service/Method`
  is not supported). KAS already solves this by supporting [WebSocket encapsulation](https://gitlab.com/gitlab-org/cluster-integration/gitlab-agent/-/blob/master/doc/kas_request_routing.md)
  for gRPC traffic when GitLab is installed on a subpath - production-proven with agentk and Runner.
- **Architectural simplicity**: Runner already communicates with KAS for job routing; telemetry follows the same path.
- **Future multiplexer support**: KAS will [act as a multiplexer](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/18194)
  routing runners across GitLab instances - telemetry routing can leverage this.
- **Server-side enrichment**: KAS can enrich or filter telemetry data without requiring Runner updates.
- **DIP decoupling**: DIP remains decoupled from CI/CD domain - no Runner token validation needed in DIP.
- **Team ownership**: Runner Core team owns both Runner and KAS, simplifying maintenance and coordination.

**Why Data Insights Platform**:

- No PostgreSQL staging table needed - data flows directly to ClickHouse
- NATS provides backpressure handling and decoupled ingestion/persistence
- Leverages existing [OTEL ingester](https://gitlab.com/gitlab-org/opstrace/opstrace/-/tree/main/go/cmd/tracing) and
  [ClickHouse exporter](https://gitlab.com/gitlab-org/opstrace/opstrace/-/blob/main/go/pkg/otel/exporter/gitlabobservabilityexporter/exporter_traces.go)
  from GitLab Observability work
- Platform is production-ready, currently powering Usage Billing for DAP

## Scope and Phases

### MVC (Minimum Viable Change)

The MVC focuses on establishing the core telemetry pipeline for GitLab.com:

1. **Runner telemetry collection**: Instrument GitLab Runner to collect timing and metadata for built-in build stages
   (`prepare_executor`, `pull_image`, `get_sources`, `restore_cache`, `step_script`, `after_script`, `archive_cache`, `upload_artifacts`)
1. **KAS telemetry proxy**: Implement KAS module to receive OTLP spans from Runner, authenticate, and forward to DIP
1. **DIP pipeline**: Set up and configure a new Data Insights Platform instance to ingest, enrich,
   and store spans in ClickHouse
1. **ClickHouse schema**: Create `ci_job_telemetry_spans` table with core columns
1. **Internal dashboards**: Enable the DevExp team (Customer 0) to build Grafana dashboards for GitLab.com CI/CD performance

**MVC explicitly excludes**:

- Job Router telemetry (KAS spans) - Phase 2
- Rails job lifecycle spans - Phase 3
- Self-Managed and Dedicated deployment - Phase 4
- In-product UI visualization
- Automated alerting
- Resource usage metrics (CPU, memory, disk I/O)
- CI Functions DAG telemetry (nested function calls)

### Post-MVC phases

1. **Phase 2 - Job Router integration**: Add telemetry from KAS Job Router (scheduling spans: `job_pending`, `job_routing`, `job_admitted`, `job_assigned`, `job_running`)
1. **Phase 3 - Rails integration**: Add job lifecycle spans from Rails (`job_lifecycle` root span, `job_queued` for queue time, wrap-up processing)
1. **Phase 4 - Self-Managed and Dedicated**: Deploy DIP components for self-managed environments (Dedicated through GET/Instrumentor; Self-Managed depends on [OAK](/handbook/engineering/architecture/design-documents/selfmanaged_segmentation/))
1. **Phase 5 - Alerting**: Implement aggregated metrics and baseline alerting
1. **Phase 6 - CI Functions DAG**: Support nested spans for CI Functions calling other functions
1. **Phase 7 - In-product visualization**: Build GitLab UI dashboards for pipeline performance insights
1. **Phase 8 - AI agent integration**: Expose telemetry through GraphQL/GLQL for GitLab Duo integration

## Cross-Team Dependencies

This initiative requires coordination across multiple teams. MVC work items can proceed in parallel once the design is approved:

| Team/Domain                      | Responsibility                                                                                                                                                          | Blocking     | Status                   |
| -------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ | ------------------------ |
| **Runner Core** (Verify)         | [Instrument Runner to collect and stream telemetry spans](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/17980#note_3022842795)                  | Yes (MVC)    | Design phase             |
| **Runner Core** (Verify)         | [KAS telemetry proxy](#kas-telemetry-module-implementation) (gRPC endpoint, DIP forwarding)                                                                             | Yes (MVC)    | Design phase             |
| **CI Platform** (Verify)         | [Rails auth endpoint](#kas-telemetry-module-implementation) (`/api/v4/internal/jobs/verify_telemetry_auth`)                                                             | Yes (MVC)    | Not started (~1 week)    |
| **Platform Insights**            | [DIP instance setup and integration](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/17980#note_3024525358) (OTEL Ingester, authentication, instance enablement) | Yes (MVC)    | [Needs development](https://gitlab.com/gitlab-org/analytics-section/platform-insights/core/-/issues/124) (~3 weeks) |
| **Platform Insights**            | CI Telemetry Exporter (OTLP→ClickHouse transformation, following [billing exporter pattern](https://gitlab.com/gitlab-org/analytics-section/platform-insights/core/-/tree/main/pkg/snowplow/exporter/billing)) | Yes (MVC)    | Not started              |
| **Runner Core** (Verify)         | [Job Router telemetry integration](#phase-2-job-router-telemetry)                                                                                                       | No (Phase 2) | Future                   |
| **Pipeline Execution** (Verify)  | [Rails job lifecycle telemetry](#phase-3-rails-integration)                                                                                                             | No (Phase 3) | Future                   |
| **Distribution**                 | [Self-Managed/Dedicated DIP packaging](#phase-4-self-managed-and-dedicated-deployment)                                                                                  | No (Phase 4) | Future                   |
| **Observability**                | Potential integration with GitLab Observability (SigNoz)                                                                                                                | No           | Coordination only        |

**Notes**:

- **Platform Insights scope** ([discussion](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/17980#note_3024525358)):
  The [OTEL Ingester](https://gitlab.com/gitlab-org/opstrace/opstrace/-/tree/main/go/cmd/tracing)
  already exists from GitLab Observability work. DIP is production-ready (powering Usage Billing for DAP).
  What's needed is enabling the [company-wide DIP instance](https://gitlab.com/gitlab-com/gl-infra/readiness/-/merge_requests/248/diffs#77e394cdb92268108e369aaad1cd4146dbdaa9b3_0_26) for CI telemetry on GitLab.com.
- **CI Telemetry Exporter**: Platform Insights will develop a new exporter following the
  [billing exporter pattern](https://gitlab.com/gitlab-org/analytics-section/platform-insights/core/-/tree/main/pkg/snowplow/exporter/billing).
  This exporter handles both OTLP→ClickHouse transformation and export in a single component (no separate Enricher roundtrip through NATS).
- For MVC (GitLab.com), KAS handles authentication (runner token + job token validation), keeping DIP decoupled from CI/CD domain.
  See [KAS telemetry module implementation](#kas-telemetry-module-implementation) for details.

**Key coordination points for MVC**:

- [Platform Insights DIP development](https://gitlab.com/gitlab-org/analytics-section/platform-insights/core/-/issues/124) (~3 weeks from prioritization for OTEL Ingester, CI Telemetry Exporter; instance enablement can proceed in parallel)
- Runner Core team coordination for telemetry instrumentation implementation

## Cost Estimation (GitLab.com)

### Assumptions

| Parameter | Value | Notes |
|-----------|-------|-------|
| Jobs per day | 7,200,000 | GitLab.com estimate |
| Spans per job | 8 | Average (not all jobs have all stages) |
| Bytes per span (uncompressed) | ~500 | Fixed columns + variable metadata |
| Compression ratio | ~3x | LZ4 compression |
| Bytes per span (compressed) | ~170 | After compression |
| Retention period | 180 days | 6 months |

### Storage calculation

| Metric | Calculation | Result |
|--------|-------------|--------|
| Daily spans | 7.2M jobs × 8 spans | 57.6M spans/day |
| Daily storage | 57.6M × 170 bytes | ~9.8 GB/day |
| Total storage | 9.8 GB × 180 days | **~1.8 TB** |

### Cost breakdown

| Component | Estimate | Notes |
|-----------|----------|-------|
| ClickHouse storage | ~$40/month | 1.8 TB at $22/TB/month |
| Ingestion compute | Shared | Existing DIP instance |
| Query compute | Shared | Existing DIP instance |
| Data ingress | Free | Runners, KAS, and DIP all on GCP |
| Data egress | ~$1/month | 30 GB inter-region at $0.036/GB (dashboard queries) |

Cost assumes CI telemetry shares the existing company-wide DIP ClickHouse instance, so incremental cost is storage and egress only.
See [pricing calculator](https://clickhouse.com/pricing?plan=enterprise&provider=gcp&region=gcp-us-east1&useCase=observability&hours=24&computeMinSize=8&computeMaxSize=8&replicas=3&storage=1800GB&storageCompressed=true&backupFrequency=24&backupRetention=30&estimateBackup=true&fullBackup=1.8TB&incrementalBackup=18GB&transfers[0][type]=inter-region&transfers[0][value]=30GB&transfers[0][region]=gcp-us-central1) for detailed assumptions (ClickHouse Cloud Enterprise, GCP).

## Design and implementation details

### Telemetry ingestion endpoint

Telemetry sources stream spans through gRPC to the OTEL Ingester (directly or through the KAS proxy).
For MVC, only Runner telemetry is in scope; Job Router telemetry is Phase 2.

```protobuf
service CITelemetry {
  // Stream spans for a job in real-time
  rpc StreamSpans(stream StreamSpansRequest) returns (StreamSpansResponse);
}

message StreamSpansRequest {
  int64 job_id = 1;
  // OTLP spans (each maps 1:1 to a ClickHouse row)
  // Repeated field enables batching (for example, 1 second or 100 spans) to reduce overhead
  repeated opentelemetry.proto.trace.v1.Span spans = 2;
}

message StreamSpansResponse {
  // Empty response - success indicated by gRPC status
}
```

The endpoint accepts OpenTelemetry Protocol (OTLP) encoded spans.
The Runner uses the OpenTelemetry Go SDK (`go.opentelemetry.io/otel`) to create spans and stream them.

**Streaming benefits**:

- Spans submitted immediately as CI Functions complete
- No memory accumulation for long-running jobs
- Graceful handling of job cancellation (partial telemetry preserved)

Authentication tokens are passed in gRPC metadata (HTTP headers), following standard gRPC conventions:

- `x-runner-token`: Runner authentication token (long-lived)
- `x-job-token`: Job token for job-runner association validation

This allows authentication to be handled by interceptors without parsing the message body.

**Authentication responsibility by path**:

| Path | Auth Handler | DIP Coupling | Notes |
|------|--------------|--------------|-------|
| Runner → KAS → DIP (MVC) | KAS | None | KAS validates runner/job tokens, forwards to DIP as trusted source |
| Job Router → DIP | Internal trust | None | Job Router runs within GitLab infrastructure |

This design keeps DIP decoupled from the CI/CD domain - DIP doesn't need to understand Runner tokens or job
tokens. KAS handles authentication since it already understands Runner/job tokens, then forwards validated
telemetry to DIP. Rails is not involved in the telemetry path.

**gRPC status codes**:

- `OK`: Span accepted for processing
- `INVALID_ARGUMENT`: Malformed span or schema validation failure
- `UNAUTHENTICATED`: Invalid or missing job/runner token
- `PERMISSION_DENIED`: Runner not assigned to this job
- `NOT_FOUND`: Job ID does not exist
- `RESOURCE_EXHAUSTED`: Rate limit exceeded or span too large

**Error handling**: Validation failures return gRPC errors with details. The Runner logs errors but does not
fail the job, as telemetry is non-critical. Transient errors (for example, `UNAVAILABLE`) may be retried with
backoff. Buffered spans can be flushed after job completion within a grace period (for example, 60 seconds) since
authentication uses runner token + job association rather than job token validity.

#### Span format

Each streamed span follows the [OTLP specification](https://opentelemetry.io/docs/specs/otlp/). Each CI Function
is a span with:

- **Span name**: The function name (for example, `pull_image`, `restore_cache`)
- **Trace ID**: The job ID encoded as 32-character hex (simple, direct mapping enables easy job correlation)
- **Span ID**: Derived deterministically from job context (for example, hash of `job_id + span_name + start_time`) to ensure uniqueness for each span
- **Parent span ID**: The parent span's ID (for example, CI Function spans reference `job_execution` as parent)
- **Timestamps**: `start_time` and `end_time` as OTLP timestamps (see [Open Question: Clock synchronization](#open-questions))
- **Attributes**:
  - Core: `ci.span.status`
  - Resource: `ci.resource.type`, `ci.resource.key`, `ci.resource.operation`, `ci.resource.hit`
  - Network: `ci.network.rx_bytes`, `ci.network.tx_bytes`
  - Operation: `ci.operation.retry_count`, `ci.operation.error_message`
  - Extended: function-specific attributes (see [Metadata attributes by function type](#metadata-attributes-by-function-type))

Example OTLP span for a cache restore operation in job `12345` (JSON representation):

```json
{
  "name": "restore_cache",
  "traceId": "00000000000000000000000000003039",
  "spanId": "EEE19B7EC3C1B174",
  "parentSpanId": "DDD19B7EC3C1B173",
  "startTimeUnixNano": "1736690408900000000",
  "endTimeUnixNano": "1736690412100000000",
  "status": { "code": "STATUS_CODE_OK" },
  "attributes": [
    { "key": "ci.span.status", "value": { "stringValue": "success" } },
    { "key": "ci.operation.retry_count", "value": { "intValue": "0" } },
    { "key": "ci.resource.type", "value": { "stringValue": "cache" } },
    { "key": "ci.resource.key", "value": { "stringValue": "ruby-gems-a1b2c3d4e5f6" } },
    { "key": "ci.resource.operation", "value": { "stringValue": "restore" } },
    { "key": "ci.resource.hit", "value": { "boolValue": true } },
    { "key": "ci.network.rx_bytes", "value": { "intValue": "52428800" } }
  ]
}
```

Note: `parentSpanId` references the `job_execution` span (`DDD19B7EC3C1B173`), which is the Runner's root span for this job.

Example spans for a complete job (simplified, showing key attributes):

| Span name          | Resource type | Resource key                              | Operation | Hit     |
| ------------------ | ------------- | ----------------------------------------- | --------- | ------- |
| `pull_image`       | `image`       | `registry.gitlab.com/.../ci-image:v2.3.1` | `pull`    | `false` |
| `get_sources`      | `repository`  | `https://gitlab.com/.../project.git`      | `fetch`   | -       |
| `restore_cache`    | `cache`       | `ruby-gems-a1b2c3d4e5f6`                  | `restore` | `true`  |
| `step_script`      | -             | -                                         | -         | -       |
| `upload_artifacts` | `artifact`    | `junit-report`                            | `upload`  | -       |
| `upload_artifacts` | `artifact`    | `coverage-html`                           | `upload`  | -       |

Note: Multiple artifacts result in multiple `upload_artifacts` spans, each with its own timing and resource key.

#### CI Function types

The telemetry system captures timing and metadata for CI Functions. Initially, these map to existing
Runner job stages, but the schema is designed to accommodate the evolving CI Functions architecture
and user-defined functions.

| Function             | Description                 | Resource type | Resource operation          | Resource key example                    |
| -------------------- | --------------------------- | ------------- | --------------------------- | --------------------------------------- |
| `pull_image`         | Docker image pull           | `image`       | `pull`                      | `registry.gitlab.com/group/project:tag` |
| `prepare_executor`   | Executor preparation        | -             | -                           | -                                       |
| `prepare_script`     | Script preparation          | -             | -                           | -                                       |
| `get_sources`        | Source repository retrieval | `repository`  | `fetch`, `clone`, or `none` | `https://gitlab.com/group/project.git`  |
| `restore_cache`      | Cache download              | `cache`       | `restore`                   | `ruby-gems-a1b2c3d4`                    |
| `download_artifacts` | Artifact download           | `artifact`    | `download`                  | `rspec-junit-report`                    |
| `step_script`        | Main script execution       | -             | -                           | -                                       |
| `after_script`       | After script execution      | -             | -                           | -                                       |
| `archive_cache`      | Cache upload                | `cache`       | `archive`                   | `ruby-gems-a1b2c3d4`                    |
| `upload_artifacts`   | Artifact upload             | `artifact`    | `upload`                    | `rspec-junit-report`                    |

As CI Functions adoption grows, additional types will be added (for example, `step_run`, `step_action`)
with their corresponding attributes.

CI Functions execute as a directed acyclic graph (DAG). The step-runner will represent each function as a separate OTLP span. When a function calls another function, those calls will become child spans in the trace hierarchy.

If function authors want to emit custom metrics, the step-runner will provide a built-in mechanism (distinct from arbitrary user script metrics, which remain a [non-goal](#non-goals)). This will automatically handle telemetry context propagation, so function authors won't need to manually pass telemetry data between functions.

#### Metadata attributes by function type

In addition to the core columns, functions report extended attributes stored in the `metadata` JSON field:

| Function             | Transfer columns            | Metadata attributes                                |
| -------------------- | --------------------------- | -------------------------------------------------- |
| `pull_image`         | `rx_bytes` = image size     | -                                                  |
| `get_sources`        | `rx_bytes` = data pulled    | `ci.git.depth`, `ci.git.filter`, `ci.git.strategy` |
| `restore_cache`      | `rx_bytes` = cache size     | -                                                  |
| `archive_cache`      | `tx_bytes` = cache size     | -                                                  |
| `download_artifacts` | `rx_bytes` = artifact size  | `ci.artifact.type`                                 |
| `upload_artifacts`   | `tx_bytes` = artifact size  | `ci.artifact.type`                                 |

Attribute descriptions:

- `ci.network.rx_bytes`: Bytes received (downloaded) during the operation. Stored in `rx_bytes` column.
- `ci.network.tx_bytes`: Bytes transmitted (uploaded) during the operation. Stored in `tx_bytes` column.
- `ci.git.depth`: Clone/fetch depth (for example, `50` for shallow clone)
- `ci.git.filter`: Partial clone filter (for example, `blob:none`)
- `ci.git.strategy`: Git strategy used (`fetch`, `clone`, `none`)
- `ci.artifact.type`: Artifact report type (`junit`, `coverage`, `archive`, etc.)
- `ci.operation.error_message`: Error details for failed operations (set through Operation attributes, not function-specific)

#### Resource abstraction

Many CI Functions interact with external resources (caches, artifacts, images, repositories). To enable efficient
aggregation queries across function types without parsing JSON, we extract common resource patterns into dedicated columns:

| Column               | Type                     | Description                                                                             |
| -------------------- | ------------------------ | --------------------------------------------------------------------------------------- |
| `resource_type`      | `LowCardinality(String)` | Category: `cache`, `artifact`, `image`, `repository`                                    |
| `resource_key`       | `String`                 | Identifier: cache key, artifact name, image URI, repo URL                               |
| `resource_operation` | `LowCardinality(String)` | Action: `pull`, `fetch`, `clone`, `none`, `restore`, `archive`, `upload`, `download`    |
| `resource_hit`       | `LowCardinality(String)` | Whether resource was found/cached (`'true'`), missing/pulled (`'false'`), or N/A (`''`) |

This enables queries like:

- "Average cache hit ratio across all projects" - filter by `resource_type = 'cache'`, aggregate `resource_hit`
- "Most frequently accessed artifacts" - filter by `resource_type = 'artifact'`, group by `resource_key`
- "Image pull frequency by registry" - filter by `resource_type = 'image'`, extract registry from `resource_key`

Functions without resources (for example, `prepare_executor`, `step_script`) leave these columns empty.

**Multiple resources**: When a function operates on multiple resources (for example, uploading several artifacts),
the Runner reports each as a separate function entry with its own timing. This enables per-resource performance analysis
and keeps the schema simple (one row = one resource operation).

### ClickHouse schema

```sql
CREATE TABLE ci_job_telemetry_spans
(
    build_id UInt64 CODEC(DoubleDelta, LZ4) DEFAULT 0,
    project_id UInt64 CODEC(DoubleDelta, LZ4) DEFAULT 0,
    runner_id UInt64 CODEC(DoubleDelta, LZ4) DEFAULT 0,
    runner_manager_system_xid String CODEC(ZSTD(1)) DEFAULT '',
    trace_id FixedString(32) CODEC(ZSTD(1)) DEFAULT '',
    span_id FixedString(16) CODEC(ZSTD(1)) DEFAULT '',
    parent_span_id FixedString(16) CODEC(ZSTD(1)) DEFAULT '',
    traversal_path String CODEC(ZSTD(3)) DEFAULT multiIf(
      coalesce(project_id, 0) != 0, dictGetOrDefault('project_traversal_paths_dict', 'traversal_path', project_id, '0/'),
      '0/'
    ),
    span_name LowCardinality(String) DEFAULT '',
    status LowCardinality(String) DEFAULT '',
    start_time DateTime64(6, 'UTC') CODEC(Delta, ZSTD(1)) DEFAULT 0,
    duration_ms UInt32 DEFAULT 0,
    retry_count UInt8 DEFAULT 0,
    resource_type LowCardinality(String) DEFAULT '',
    resource_operation LowCardinality(String) DEFAULT '',
    resource_key String CODEC(ZSTD(1)) DEFAULT '',
    resource_hit LowCardinality(String) DEFAULT '',
    rx_bytes Int64 DEFAULT -1,
    tx_bytes Int64 DEFAULT -1,
    metadata String CODEC(ZSTD(3)) DEFAULT '',
    created_at DateTime64(6, 'UTC') CODEC(Delta, ZSTD(1)) DEFAULT now(),
    version DateTime64(6, 'UTC') CODEC(Delta, ZSTD(1)) DEFAULT now(),
    deleted Bool CODEC(ZSTD(1)) DEFAULT false
)
ENGINE = ReplacingMergeTree(version, deleted)
PARTITION BY toYYYYMM(created_at)
ORDER BY (traversal_path, build_id, span_name, start_time)
TTL created_at + INTERVAL 180 DAY;
```

Notes:

- Compression codecs are based on [preliminary research](https://gitlab.com/gitlab-org/analytics-section/siphon/-/issues/172) and should be validated with representative data before table creation.
- `trace_id`, `span_id`, and `parent_span_id` store OTLP trace context as fixed-length hex strings. These enable
  reconstructing span hierarchies for CI Functions DAG execution, where functions can call other functions.
- `status` captures span outcome: `success`, `failed`, or `skipped`. Enables filtering for failed operations.
- `retry_count` tracks retry attempts for operations that support retries (cache, artifact operations).
- `runner_id` and `runner_manager_system_xid` enable runner-level performance analysis without joining to `ci_finished_builds`.
- `traversal_path` enables org/group/project level reporting using
  [Siphon-like hierarchy de-normalization](https://docs.gitlab.com/development/database/clickhouse/clickhouse_table_design_with_siphon/#create-a-hierarchy-lookup-optimized-table).
  The value is computed at insert time from a dictionary lookup.
- `resource_type`, `resource_key`, `resource_operation`, and `resource_hit` enable efficient aggregation queries (for example, cache hit ratios) without JSON extraction. See [Resource abstraction](#resource-abstraction).
- `rx_bytes` and `tx_bytes` track bytes received and transmitted during network operations. This enables transfer rate analysis
  (`rx_bytes / duration_ms` for download speed) and cross-function aggregations. Populated based on function type:
  downloads (`pull_image`, `get_sources`, `restore_cache`, `download_artifacts`) set `rx_bytes`;
  uploads (`archive_cache`, `upload_artifacts`) set `tx_bytes`.
  Default is `-1` (not reported/unavailable) to distinguish from `0` (reported as zero bytes). Use `WHERE rx_bytes >= 0` to filter to spans that reported the metric.
- `metadata` is stored as `String` rather than ClickHouse's native `JSON` type. While the `JSON` type (stable since ClickHouse 24.1)
  offers direct path access, GitLab still supports ClickHouse 23.x and existing tables use `String` for JSON data.
  We follow this convention for consistency. The `resource_*` columns handle the most common query patterns;
  `metadata` is for less-frequently-queried fields.
- The ORDER BY columns `(traversal_path, build_id, span_name, start_time)` also serve as the PRIMARY KEY for deduplication in ReplacingMergeTree.
- **Span ordering**: Spans can arrive out of order. Child spans reference their parent through `parent_span_id`, and the
  hierarchy is reconstructed at query time by joining on `span_id = parent_span_id`.
  This follows standard OTLP behavior for distributed tracing.
  Parent spans (for example, `job_execution`) are streamed when they complete, after their child spans.
- `traversal_path` is first in ORDER BY to optimize queries filtering by project or namespace hierarchy.
- End time can be computed as `start_time + duration_ms` when needed; storing only `start_time` reduces storage.
- `duration_ms` is materialized for efficient filtering and aggregation without computing from timestamps.
- 180-day TTL matches existing time spans available in the GitLab dashboards.

#### Span hierarchy

The following diagram illustrates the span hierarchy for a typical job:

```mermaid
gantt
    title CI Job Telemetry - Span Hierarchy Example (Job #12345)
    dateFormat HH:mm:ss
    axisFormat %H:%M:%S

    section Depth 1 - Rails
    job_lifecycle (root)           :crit, rails, 00:00:00, 3m

    section Depth 2 - Job Router
    job_pending                    :active, jr1, 00:00:00, 3s
    job_routing                    :active, jr2, after jr1, 2s
    job_admitted                   :active, jr3, after jr2, 2s
    job_assigned                   :active, jr4, after jr3, 1s
    job_running                    :active, jr5, 00:00:08, 170s

    section Depth 3 - Runner
    job_execution                  :exec, 00:00:08, 170s

    section Depth 4 - CI Functions
    prepare_executor               :prep, 00:00:08, 4s
    pull_image                     :pull, after prep, 13s
    get_sources                    :git, after pull, 10s
    restore_cache                  :cache, after git, 7s
    step_script                    :script, after cache, 108s
    archive_cache                  :archive, after script, 8s
    upload_artifacts (junit)       :up1, after archive, 7s
    upload_artifacts (coverage)    :up2, after up1, 5s
```

The Job Router spans align with the [job state machine](/handbook/engineering/architecture/design-documents/runner_job_router/#phase-3-full-job-orchestration): `pending → routing → admitted → assigned → running`. The Runner's `job_execution` span runs within the Job Router's `job_running` state and owns all CI Function spans as children.

The hierarchy depth is extensible. As CI Functions mature, nested function calls (for example, `step_run` invoking `step_action`) would add deeper levels to the trace.

### Data Insights Platform pipeline

The telemetry pipeline leverages the [Data Insights Platform](/handbook/engineering/architecture/design-documents/data_insights_platform/)
components, reusing existing infrastructure from GitLab Observability:

1. **OTEL Ingester**: Receives OTLP telemetry from Runner, validates authentication, and publishes to NATS.
   Based on the existing [tracing ingester](https://gitlab.com/gitlab-org/opstrace/opstrace/-/tree/main/go/cmd/tracing).

1. **CI Telemetry Exporter**: Consumes OTLP events from NATS, transforms them into ClickHouse rows, and inserts
   into the `ci_job_telemetry_spans` ClickHouse table. This follows the
   [billing exporter pattern](https://gitlab.com/gitlab-org/analytics-section/platform-insights/core/-/tree/main/pkg/snowplow/exporter/billing)
   where transformation and export happen in a single component (no separate Enricher roundtrip through NATS).

   **Transformation logic**:
   - `span_name` ← OTLP span name
   - `start_time` ← OTLP span start timestamp
   - `duration_ms` ← computed from OTLP span timestamps
   - `resource_type`, `resource_key`, `resource_operation`, `resource_hit` ← extracted from `ci.resource.*` span attributes
   - `metadata` ← all span attributes serialized as JSON string
   - `project_id` ← extracted from OTLP resource attributes (used by ClickHouse to compute `traversal_path`)

**Benefits of this approach**:

- No PostgreSQL staging table - reduces database load and complexity
- NATS provides backpressure handling for high-volume telemetry
- Single NATS hop (no Enricher→NATS→Exporter roundtrip) reduces latency
- Decoupled ingestion and persistence enables independent scaling
- Reuses battle-tested components from GitLab Observability
- Follows established pattern from billing exporter

#### Data transformation example

This example shows how a job with multiple CI Functions is transformed as it flows through the pipeline.
Each streamed span results in a ClickHouse row.

**Trace and span ID encoding**:

- **Trace ID**: The job ID encoded as a zero-padded 32-character hex string: `fmt.Sprintf("%032x", jobID)`. For job ID `12345`, this produces `00000000000000000000000000003039`. All spans for the same job share this trace ID.
- **Span IDs**: All span IDs (including the root span) are derived from job context (for example, hash of `job_id + span_name + start_time`) to ensure uniqueness across job executions.
- **Parent span ID**: CI Function spans reference the `job_execution` span ID as their parent, establishing the hierarchy.

**1. Runner streams OTLP spans (shown as batch for illustration):**

```json
{
  "resourceSpans": [{
    "resource": {
      "attributes": [
        { "key": "ci.job.id", "value": { "intValue": "12345" } },
        { "key": "ci.project.id", "value": { "intValue": "67890" } },
        { "key": "ci.runner.id", "value": { "intValue": "1001" } },
        { "key": "ci.runner_manager.system_xid", "value": { "stringValue": "r_vMRp4ZzJkLy2" } }
      ]
    },
    "scopeSpans": [{
      "spans": [
        {
          "name": "restore_cache",
          "traceId": "00000000000000000000000000003039",
          "spanId": "EEE19B7EC3C1B174",
          "parentSpanId": "DDD19B7EC3C1B173",
          "startTimeUnixNano": "1736690408900000000",
          "endTimeUnixNano": "1736690412100000000",
          "attributes": [
            { "key": "ci.resource.type", "value": { "stringValue": "cache" } },
            { "key": "ci.resource.key", "value": { "stringValue": "ruby-gems-a1b2c3d4" } },
            { "key": "ci.resource.operation", "value": { "stringValue": "restore" } },
            { "key": "ci.resource.hit", "value": { "boolValue": true } }
          ]
        },
        {
          "name": "step_script",
          "traceId": "00000000000000000000000000003039",
          "spanId": "FFF19B7EC3C1B175",
          "parentSpanId": "DDD19B7EC3C1B173",
          "startTimeUnixNano": "1736690412100000000",
          "endTimeUnixNano": "1736690532100000000",
          "attributes": []
        },
        {
          "name": "upload_artifacts",
          "traceId": "00000000000000000000000000003039",
          "spanId": "AAA19B7EC3C1B176",
          "parentSpanId": "DDD19B7EC3C1B173",
          "startTimeUnixNano": "1736690532100000000",
          "endTimeUnixNano": "1736690535600000000",
          "attributes": [
            { "key": "ci.resource.type", "value": { "stringValue": "artifact" } },
            { "key": "ci.resource.key", "value": { "stringValue": "junit-report" } },
            { "key": "ci.resource.operation", "value": { "stringValue": "upload" } }
          ]
        },
        {
          "name": "upload_artifacts",
          "traceId": "00000000000000000000000000003039",
          "spanId": "BBB19B7EC3C1B177",
          "parentSpanId": "DDD19B7EC3C1B173",
          "startTimeUnixNano": "1736690535600000000",
          "endTimeUnixNano": "1736690538200000000",
          "attributes": [
            { "key": "ci.resource.type", "value": { "stringValue": "artifact" } },
            { "key": "ci.resource.key", "value": { "stringValue": "coverage-html" } },
            { "key": "ci.resource.operation", "value": { "stringValue": "upload" } }
          ]
        }
      ]
    }]
  }]
}
```

**2. CI Telemetry Exporter transforms OTLP spans into ClickHouse rows:**

Each OTLP span maps 1:1 to a ClickHouse row. The exporter extracts span attributes into columns:

| `build_id` | `span_name`        | `status`  | `duration_ms` | `retry_count` | `resource_type` | `resource_key`       | `resource_hit` |
| ---------- | ------------------ | --------- | ------------- | ------------- | --------------- | -------------------- | -------------- |
| 12345      | `restore_cache`    | `success` | 3200          | 0             | `cache`         | `ruby-gems-a1b2c3d4` | `true`         |
| 12345      | `step_script`      | `success` | 120000        | 0             |                 |                      |                |
| 12345      | `upload_artifacts` | `success` | 3500          | 0             | `artifact`      | `junit-report`       |                |
| 12345      | `upload_artifacts` | `failed`  | 2600          | 2             | `artifact`      | `coverage-html`      |                |

Field mapping:

- `build_id` ← `resource.attributes["ci.job.id"]`
- `project_id` ← `resource.attributes["ci.project.id"]`
- `runner_id` ← `resource.attributes["ci.runner.id"]`
- `runner_manager_system_xid` ← `resource.attributes["ci.runner_manager.system_xid"]`
- `traversal_path` ← computed automatically by ClickHouse from `project_id` through dictionary lookup
- `trace_id` ← `span.traceId`
- `span_id` ← `span.spanId`
- `parent_span_id` ← `span.parentSpanId`
- `span_name` ← `span.name`
- `status` ← `attributes["ci.span.status"]`
- `retry_count` ← `attributes["ci.operation.retry_count"]`
- `start_time` ← `span.startTimeUnixNano` (converted)
- `duration_ms` ← computed from `span.endTimeUnixNano - span.startTimeUnixNano`
- `resource_*` ← extracted from `ci.resource.*` span attributes
- `rx_bytes` ← `attributes["ci.network.rx_bytes"]`
- `tx_bytes` ← `attributes["ci.network.tx_bytes"]`
- `metadata` ← remaining span attributes serialized as JSON (includes `ci.operation.error_message` for failed spans)

**3. ClickHouse Exporter inserts multiple rows:**

```sql
INSERT INTO ci_job_telemetry_spans
  (build_id, project_id, runner_id, runner_manager_system_xid,
   trace_id, span_id, parent_span_id, span_name, status,
   start_time, duration_ms, retry_count,
   resource_type, resource_key, resource_operation, resource_hit,
   rx_bytes, tx_bytes, metadata)
VALUES
  (12345, 67890, 1001, 'r_vMRp4ZzJkLy2',
   '00000000000000000000000000003039', 'EEE19B7EC3C1B174', 'DDD19B7EC3C1B173', 'restore_cache', 'success',
   '2025-01-12 14:30:08.900', 3200, 0,
   'cache', 'ruby-gems-a1b2c3d4', 'restore', 'true',
   52428800, 0, '{}'),
  (12345, 67890, 1001, 'r_vMRp4ZzJkLy2',
   '00000000000000000000000000003039', 'FFF19B7EC3C1B175', 'DDD19B7EC3C1B173', 'step_script', 'success',
   '2025-01-12 14:30:12.100', 120000, 0,
   '', '', '', '',
   0, 0, '{}'),
  (12345, 67890, 1001, 'r_vMRp4ZzJkLy2',
   '00000000000000000000000000003039', 'AAA19B7EC3C1B176', 'DDD19B7EC3C1B173', 'upload_artifacts', 'success',
   '2025-01-12 14:32:12.100', 3500, 0,
   'artifact', 'junit-report', 'upload', '',
   0, 1048576, '{"ci.artifact.type":"junit"}'),
  (12345, 67890, 1001, 'r_vMRp4ZzJkLy2',
   '00000000000000000000000000003039', 'BBB19B7EC3C1B177', 'DDD19B7EC3C1B173', 'upload_artifacts', 'failed',
   '2025-01-12 14:32:15.600', 2600, 2,
   'artifact', 'coverage-html', 'upload', '',
   0, 2097152, '{"ci.artifact.type":"coverage","ci.operation.error_message":"connection timeout"}');
```

The `traversal_path` column is computed automatically by ClickHouse using the `DEFAULT` expression
that looks up the project's namespace hierarchy from `project_traversal_paths_dict`.

### Multi-source trace coordination

Multiple components (Rails, Job Router, Runner) contribute spans for the same job. To enable unified traces
across these sources:

1. **Rails initializes trace context**: When a job becomes pending, Rails creates the trace context:
   - `trace_id`: Derived from job ID (32-char hex encoding)
   - Root `span_id`: Generated for the `job_lifecycle` span

1. **Trace context passed to Runner**: The trace context is included in the job request payload
   (`/api/v4/jobs/request` response), allowing the Runner to start its trace with the pre-initialized context.

1. **All sources reference the same trace ID**: Rails, Job Router, and Runner all use the same `trace_id`,
   enabling observability platforms to join spans from different sources into a unified trace view.

```mermaid
sequenceDiagram
    participant Rails as GitLab Rails
    participant Runner as GitLab Runner
    participant DIP as OTEL Ingester (DIP)

    Note over Rails: Job becomes pending
    Rails->>Rails: Initialize trace context<br/>(trace_id from job_id, root span_id)

    Runner->>Rails: Request job
    Rails->>Rails: Set job status to running
    Rails-->>Runner: Job payload + trace context<br/>(trace_id, parent_span_id)

    Note over Runner: Runner executes job, streams spans as they complete
    Runner->>DIP: Stream prepare_executor span
    Runner->>DIP: Stream pull_image span
    Runner->>DIP: Stream get_sources span
    Runner->>DIP: Stream step_script span
    Runner->>DIP: Stream upload_artifacts span
    Runner->>DIP: Stream root job_execution span

    Runner->>Rails: Update job status (success/failed)
```

NOTE:
Spans are streamed when they **complete** (with full duration), not at start and end.
This diagram shows the MVC scenario (Runner telemetry only). Post-MVC phases will add:

- **Phase 2**: Job Router (KAS) spans (`job_pending`, `job_routing`, `job_admitted`, `job_assigned`, `job_running`)
- **Phase 3**: Rails `job_lifecycle` span wrapping the entire job duration

### GitLab Runner changes

The Runner streams telemetry spans in real-time as each CI Function completes.
A persistent gRPC connection to KAS is established at job start and used throughout execution.
Key implementation points:

1. **gRPC streaming**: Open a `StreamSpans` connection at job start, stream spans as CI Functions complete
1. **Timing collection**: Runner already tracks section start/end for trace log output; extend this to stream structured span data. The trace context (`trace_id`, `span_id`) enables future [correlation with CI job logs](#ci-job-log-correlation).
1. **Metadata enrichment**: Add relevant context (image names, cache keys, Git parameters) from the job configuration
1. **Graceful degradation**: Telemetry is best-effort. If the stream fails, buffer spans locally and retry with backoff. Spans that cannot be sent before a timeout (for example, 60 seconds after job completion) are dropped. Do not fail the job for telemetry issues.
1. **Feature negotiation**: Runner uses feature negotiation to determine GitLab capabilities. Add a new feature `job_telemetry` to `GitlabFeatures` that GitLab returns when the endpoint is available through the `/api/v4/jobs/:id/request` response under the `features` object. Runner checks this before attempting to open the telemetry stream.
1. **CI Functions support**: As the Runner adopts CI Functions, each function becomes a streamed span
1. **Connection lifecycle**: Stream closes gracefully after `job_execution` span is sent (after `after_script` and artifact upload)

NOTE: See [Open Question: Runner implementation approach](#open-questions) for additional implementation details to be decided.

#### Step-runner telemetry integration

When using the step-runner for CI Functions execution, telemetry flows through a `FollowSpan()` streaming API
(similar to the existing `FollowLogs()` pattern for log streaming):

```mermaid
sequenceDiagram
    box rgba(255, 180, 130, 0.5) Job Execution
        participant Step as CI Function (Step)
        participant SR as Step Runner
        participant Runner as GitLab Runner
    end
    box rgba(130, 200, 200, 0.5) Telemetry Path
        participant KAS as KAS (Job Router)
        participant DIP as Data Insights Platform
    end

    Note over Step,SR: Step emits spans during execution
    Step->>SR: Emit span (via SDK)
    SR->>SR: Apply span filter (enrich with resource metrics)
    SR->>Runner: FollowSpan() stream
    Runner->>KAS: gRPC stream (OTLP)
    KAS->>DIP: Forward to OTEL Ingester
```

**Key architectural points**:

1. **`FollowSpan()` API**: Step-runner streams spans to Runner using an API pattern consistent with `FollowLogs()`.
   This keeps the telemetry data flow aligned with other Runner-to-step-runner communication patterns.

1. **Span filters (Platform Services)**: The step-runner can apply "span filters" to enrich spans with additional
   context before streaming to Runner. These filters are loaded as [Platform Services](https://gitlab.com/gitlab-org/gitlab-runner/-/work_items/39216)
   (OCI images pulled using the same mechanism as CI Functions). Use cases include:
   - Adding resource consumption metrics (CPU, memory) from the execution environment
   - Enriching spans with container metadata (image digests, versions)
   - Environment-specific instrumentation (Kubernetes pod metrics, VM stats)

1. **Resource metrics collection**: Resource usage metrics (CPU, RAM, disk I/O) are collected through
   environment-specific plugins rather than being built into the step-runner. This allows:
   - Docker executor: Container stats through Docker API
   - Kubernetes executor: Metrics Server or async metrics channel (resource metrics are outside the Pod)
   - Shell executor: `/proc` parsing or cgroup metrics

1. **`FollowResults` replacement**: OTLP spans can capture CI Function inputs/outputs through span attributes,
   potentially replacing the need for a separate `FollowResults` API. Span metadata can include:
   - Function inputs (with appropriate masking for sensitive values)
   - Function outputs and return codes
   - Container versions and image hashes for debugging and version locking

This architecture is aligned with the [Runner Technical Vision](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/18194)
and enables extensible telemetry collection without coupling the step-runner to specific execution environments.

### Rate limiting and security

- gRPC stream authenticated by both runner token and job token (dual authentication)
  - Runner token validates the runner is authorized (long-lived token)
  - Job token validates the job was recently executed by this runner (allows a grace period after job
    completion for buffered spans to be flushed, for example 60 seconds). One implementation option: when the
    job completes, store the token in a Redis key with a short TTL (~60s). The telemetry endpoint checks
    Redis for validity, avoiding changes to job token lifecycle semantics.
- Rate limited per stream: maximum spans per second per job (protects against runaway telemetry)
- Individual span size limited to 4 KB (sufficient for metadata, prevents abuse)
- Maximum spans per job: 1000 (covers complex jobs with many CI Functions)

## Threat Model

This section analyzes security considerations for the telemetry endpoint.

### Assets

| Asset           | Description                                              | Sensitivity                           |
| --------------- | -------------------------------------------------------- | ------------------------------------- |
| Telemetry data  | Timing and metadata for CI Functions                     | Low - operational metrics, no secrets |
| Job tokens      | Authentication tokens for Runner-to-GitLab communication | High - grants job-scoped API access   |
| ClickHouse data | Aggregated telemetry across projects                     | Medium - could reveal usage patterns  |

### Threat actors

| Actor                     | Capability                          | Motivation                         |
| ------------------------- | ----------------------------------- | ---------------------------------- |
| Malicious Runner operator | Controls Runner infrastructure      | Data exfiltration, resource abuse  |
| Compromised job           | Code execution within job container | Lateral movement, data injection   |
| External attacker         | Network access to GitLab API        | DoS, data manipulation             |

### Threats and mitigations

#### T1: Unauthorized telemetry submission

**Threat**: Attacker submits fake telemetry data for jobs they don't control.

**Mitigations**:

- Dual authentication required: both job token and runner token
- Job token validated against the specific job ID in the URL
- Runner token validated against the runner assigned to the job (`Ci::Build#runner_id`)

#### T2: Telemetry data injection

**Threat**: Malicious metadata values used to attack downstream systems (ClickHouse, Grafana).

**Mitigations**:

- Strict schema validation on all input fields
- Span names validated against known function types (built-in Runner functions and registered CI Functions)
- Metadata field validation (type checking, length limits)
- ClickHouse Exporter handles type conversion and escaping during batch insertion

#### T3: Denial of service through excessive streaming

**Threat**: Attacker streams excessive spans to exhaust resources.

**Mitigations**:

- Individual span size limit: 4 KB
- Maximum spans per job: 1000
- Rate limiting: Maximum spans per second per stream
- gRPC flow control provides natural backpressure
- Stream terminated if job completes or is canceled

#### T4: Information disclosure through metadata

**Threat**: Sensitive information leaked through metadata fields (for example, image names containing tokens).

**Mitigations**:

- Metadata fields are predefined with known semantics (for example, only textual field allowed is `resource_key`)
- Maximum number of metadata fields available for storage per CI Function: 10
- Documentation warns against embedding secrets in CI/CD Function metadata
- Future: Consider some form of introspection on CI Functions so that administrators can review
  generated telemetry metadata.
- Future: Consider scrubbing patterns that look like tokens/credentials

#### T5: Timing-based information disclosure

**Threat**: Telemetry timing data reveals information about job internals to unauthorized users.

**Mitigations**:

- Telemetry data inherits project visibility permissions
- ClickHouse queries filtered by project access
- No cross-project aggregation without explicit permission

### Security controls summary

| Control          | Implementation                           |
| ---------------- | ---------------------------------------- |
| Authentication   | CI job and runner token                  |
| Authorization    | Runner-to-job assignment verification    |
| Input validation | Schema validation, allowlists            |
| Rate limiting    | Per-stream rate limit, max spans per job |
| Size limiting    | 4 KB per span, 1000 spans max per job    |
| Data isolation   | Project-scoped queries in ClickHouse     |

## Relationship to GitLab Observability

[GitLab Observability](https://docs.gitlab.com/operations/observability/) is building a comprehensive observability platform
for monitoring applications and infrastructure. This CI job telemetry work is **complementary**, not competing:

### How they relate

| Aspect              | GitLab Observability                          | CI Job Telemetry                                   |
| ------------------- | --------------------------------------------- | -------------------------------------------------- |
| **Focus**           | Pipeline and job traces/metrics               | End-to-end job lifecycle telemetry                 |
| **Data source**     | Rails (post-completion export)                | Multi-source: Runner, Job Router (KAS), Rails      |
| **Instrumentation** | Opt-in with `GITLAB_OBSERVABILITY_EXPORT` var | Automatic (built into GitLab components)           |
| **Granularity**     | Job-level timing from Rails perspective       | Sub-job spans (cache, artifacts, git, scripts)     |
| **Data access**     | SigNoz UI (embedded iframe)                   | Direct ClickHouse queries, GitLab APIs             |

### Complementary value

GitLab Observability exports pipeline and job spans from Rails when pipelines complete (job names, durations, status,
runner info). CI Job Telemetry complements this with:

1. **Sub-job granularity**: Telemetry from inside the Runner (image pulls, cache operations, Git fetches) that Rails cannot observe
2. **Real-time streaming**: Data flows during job execution, not just at completion
3. **Multi-source spans**: Combines telemetry from Runner, Job Router (KAS), and Rails for end-to-end visibility
4. **Correlation potential**: Both use OTLP format, enabling future correlation between the two systems

### Architecture differences

GitLab Observability embeds [SigNoz](https://signoz.io/) in an iframe, with SigNoz managing its own ClickHouse instance
for trace and metrics storage. This proposal uses GitLab's Data Insights Platform (DIP) with direct ClickHouse storage,
keeping CI telemetry data within GitLab's direct control.

### Managing overlap risk

As both initiatives evolve, there is potential for duplicate work streams, particularly around visualization
(both may build dashboards for CI/CD metrics).

By adopting OTLP as our telemetry format, we significantly reduce format alignment risk - both this proposal
and GitLab Observability (through SigNoz) use OpenTelemetry.

To mitigate remaining risks:

1. **Regular sync**: Maintain communication between Verify and Observability teams
2. **Data bridging**: Evaluate whether CI telemetry could be exported to SigNoz for unified observability views
   (OTLP format makes this straightforward)

Regardless of these considerations, CI job telemetry addresses an immediate need that cannot wait for
broader Observability platform alignment - teams need sub-job performance data today.

## Alternative Solutions

### Alternative 1: Parse telemetry from trace logs

**Approach**: Parse structured telemetry data embedded in job trace logs.

**Pros**:

- No new endpoint needed
- Runner changes minimal (mostly log formatting)

**Cons**:

- Requires parsing potentially large log files
- Higher computational cost on GitLab side
- More brittle (log format changes could break parsing)
- Cannot capture data for operations after trace is closed

**Decision**: Rejected in favor of dedicated endpoint for simplicity and reliability.

### Alternative 2: Custom JSON format

**Approach**: Use a custom JSON schema instead of OTLP for telemetry data.

**Pros**:

- Simpler to implement initially
- Easier to debug (plain JSON)
- No dependency on OpenTelemetry libraries

**Cons**:

- Custom schema requires manual versioning and evolution
- No span hierarchy (flat list of functions)
- Requires conversion layer if we later want to integrate with observability platforms
- Misses opportunity to align with industry standards

**Decision**: Rejected. While simpler initially, the lack of span hierarchy and future integration
capabilities make this less attractive than OTLP, especially given that OpenTelemetry libraries
are already available in both Rails and Go.

<details>
<summary>Example custom JSON payload (for reference)</summary>

```json
{
  "schema_version": "1.0",
  "reported_at": "2025-01-12T14:32:45.123Z",
  "functions": [
    {
      "name": "pull_image",
      "start_time": "2025-01-12T14:29:58.150Z",
      "duration_ms": 1850,
      "metadata": {
        "resource_type": "image",
        "resource_key": "registry.gitlab.com/mygroup/myproject/ci-image:v2.3.1",
        "resource_operation": "pull",
        "resource_hit": false
      }
    },
    {
      "name": "get_sources",
      "start_time": "2025-01-12T14:30:02.400Z",
      "duration_ms": 6500,
      "metadata": {
        "resource_type": "repository",
        "resource_key": "https://gitlab.com/mygroup/myproject.git",
        "resource_operation": "fetch",
        "git_depth": 50,
        "git_filter": "blob:none"
      }
    },
    {
      "name": "restore_cache",
      "start_time": "2025-01-12T14:30:08.900Z",
      "duration_ms": 3200,
      "metadata": {
        "resource_type": "cache",
        "resource_key": "ruby-gems-a1b2c3d4e5f6",
        "resource_operation": "restore",
        "resource_hit": true
      }
    },
    {
      "name": "step_script",
      "start_time": "2025-01-12T14:30:14.600Z",
      "duration_ms": 135400
    },
    {
      "name": "upload_artifacts",
      "start_time": "2025-01-12T14:32:35.500Z",
      "duration_ms": 9500,
      "metadata": {
        "resource_type": "artifact",
        "resource_key": "rspec-junit-report",
        "resource_operation": "upload",
        "artifact_type": "junit"
      }
    }
  ]
}
```

</details>

### Alternative 3: HTTP batch endpoint

**Approach**: Use HTTP POST to submit all spans at job completion instead of gRPC streaming.

**Pros**:

- Simpler to implement initially
- Easier to debug (JSON payloads)
- Consistent with existing Runner-to-GitLab HTTP communication

**Cons**:

- No real-time visibility during job execution
- Memory accumulation for long-running jobs
- Doesn't align with Job Router's gRPC-based architecture
- All-or-nothing: job cancellation loses all telemetry

**Decision**: Rejected for MVC. gRPC streaming provides real-time telemetry and aligns with the Job Router architecture.
However, see Alternative 4 below for OTLP/HTTP consideration.

### Alternative 4: OTLP/HTTP instead of gRPC

**Approach**: Use OTLP/HTTP (POST with protobuf body) instead of gRPC streaming.

**Pros**:

- Works over HTTP/1.1, through corporate proxies, through Cloudflare
- Works on subpath installs without WebSocket encapsulation
- No HTTP/2 dependency
- Simpler transport layer
- [Duo Workflow learned this lesson](/handbook/engineering/architecture/design-documents/duo_workflow/decisions/002_add_websocket_support/) when they had to add WebSocket support for gRPC compatibility

**Cons**:

- No true streaming (must batch spans)
- Higher latency due to batching delay
- Higher memory footprint (must buffer spans for batch POSTs rather than streaming immediately)
- Less alignment with Job Router's gRPC-based architecture

**Note**: The [DIP OTEL Ingester](https://gitlab.com/gitlab-org/opstrace/opstrace/-/tree/main/go/cmd/tracing)
already supports both gRPC and HTTP through the standard OpenTelemetry Collector's `otlpreceiver`.

**Decision**: Worth reconsidering. The current design uses gRPC for consistency with Job Router and streaming
support. However, if streaming isn't critical (batched POSTs at intervals may suffice), OTLP/HTTP could
simplify the architecture by potentially eliminating the need for KAS as a transport proxy. This is an
open question for further discussion with the Runner team.

### Alternative 5: Off-the-shelf OTEL backends (OTEL Collector, Jaeger, Tempo)

**Approach**: Use the standard [OpenTelemetry Collector](https://opentelemetry.io/docs/collector/) with its
[ClickHouse exporter](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/exporter/clickhouseexporter)
instead of custom DIP components.

**Pros**:

- Battle-tested, production-ready infrastructure
- Could replace KAS proxy, DIP Ingester, NATS, and CI Telemetry Exporter
- Active community and ecosystem
- GitLab's own (divested) observability tracing effort validated this pattern

**Cons**:

- **Schema control**: OTEL Collector's ClickHouse exporter uses a generic schema. We need denormalized
  columns (for example, `job_id`, `project_id`, `cache_key`) for fast CI-specific queries. This would require either:
  - Custom processor in the Collector pipeline, or
  - Materialized Views in ClickHouse to extract CI attributes
- **Operational ownership**: Who operates the OTEL Collector in production? Infrastructure team capacity needed.
- **Self-Managed compatibility**: Must ensure the Collector version works across customer environments
- **Auth integration**: Collector doesn't natively integrate with GitLab's job token authentication

**Note**: The [existing DIP OTEL Ingester](https://gitlab.com/gitlab-org/opstrace/opstrace/-/tree/main/go/cmd/tracing)
is built on the standard OpenTelemetry Collector, which already supports both gRPC (port 4317) and
HTTP (port 4318) through `otlpreceiver`. This means DIP can accept either protocol without additional development.
Note that the DIP OTEL Ingester would also require customization to support denormalized columns -
this tradeoff applies equally to both approaches.

**Decision**: Not chosen for MVC primarily due to **ownership considerations**. The transformation
logic to denormalize span attributes into CI-specific columns is needed regardless of which component
performs it. The key distinction is:

- **OTEL Collector approach**: Platform Insights (DIP team) would own the ClickHouse exporter and
  CI-specific customizations
- **CI Telemetry Exporter approach**: Follows the billing exporter pattern where the consuming team
  (CI/Verify) owns the transformation logic

The current design keeps CI telemetry transformation ownership with the CI domain. However, this
remains a valid option for future consideration if ownership boundaries change.

### Alternative 6: ClickStack

**Approach**: Use [ClickStack](https://clickhouse.com/docs/use-cases/observability/clickstack/overview),
ClickHouse's OpenTelemetry-native observability stack with HyperDX UI.

**Pros**:

- Native OTLP ingestion out of the box
- Includes HyperDX UI for trace exploration and dashboards
- Available as managed (ClickHouse Cloud) or open source

**Schema approaches for CI-specific queries**:

ClickStack's [`otel_traces` schema](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/schemas#traces)
uses `Map(LowCardinality(String), String)` for span attributes, not denormalized columns. It also uses
[`MATERIALIZED` columns](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/schemas#traces)
to extract frequently-queried attributes at insert time (for example, `__hdx_materialized_rum.sessionId`
for session replay, and Kubernetes attributes like `k8s.cluster.name`).

Three approaches exist for CI-specific queries:

1. **Map key queries**: Query attributes directly (for example, `SpanAttributes['ci.job.id']`).
   [Bloom filter indexes](https://clickhouse.com/docs/use-cases/observability/clickstack/ingesting-data/schemas#traces)
   on `SpanAttributes` keys and values help with point lookups, but aggregations are slower since all
   values are strings.
2. **Materialized View approach**: Create a `ci_job_telemetry_spans` table populated by an
   [MV](https://clickhouse.com/docs/use-cases/observability/clickstack/materialized_views)
   from the system-wide `otel_traces` table (filtered by `service_name = 'gitlab-ci'`), extracting
   denormalized columns. This follows ClickStack's own `MATERIALIZED` column pattern.
3. **ClickHouse JSON type** (v25.3+): The
   [JSON type](https://clickhouse.com/docs/sql-reference/data-types/newjson) stores the
   [most frequently used paths as native sub-columns](https://clickhouse.com/docs/sql-reference/data-types/newjson#handling-paths-with-shared-data-structure)
   (up to `max_dynamic_paths`, default 1024), with
   [type hints](https://clickhouse.com/docs/sql-reference/data-types/newjson#type-hints)
   guaranteeing specific paths are always promoted. This could **reduce** the need for
   denormalized columns and MVs, though type hints are essentially declaring your schema
   upfront (a form of denormalization). Whether this provides meaningful advantages over
   the MV approach needs evaluation with our expected query patterns. Only
   [production-ready from **ClickHouse v25.3**](https://clickhouse.com/docs/sql-reference/data-types/newjson).

**Cons**:

- **Authentication gap**: The OTEL Collector does not natively support GitLab job token validation.
  Without KAS as the auth proxy, a new authentication gateway would be needed, which would not
  be as easy for the Runner Core team to maintain.
- **Operational ownership**: Who runs and maintains the ClickStack instance in production?
- **ClickStack schema stability**: MVs and MATERIALIZED columns depend on ClickStack's schema
  remaining stable across upgrades.
- **JSON type availability**: The JSON type optimization (approach 3) requires CH 25.3+, but
  approaches 1 and 2 work with any ClickHouse version.

**Decision**: ClickStack is a serious contender to replace the current DIP-based approach.
The Map-based query and MV approaches work with current ClickHouse versions today. The JSON
type (CH 25.3+, targeted for GitLab 19.0) may further simplify the schema, though whether it
provides meaningful advantages over the MV approach needs evaluation with our expected query patterns.
The main open concerns are authentication (the OTEL Collector lacks native GitLab token validation,
so some auth proxy component is still needed) and operational ownership.
See [open question on ClickHouse JSON columns](#open-questions) for timeline details.

## Future Considerations

This section details the post-MVC phases outlined in [Scope and Phases](#post-mvc-phases).

### Phase 2: Job Router telemetry

The [Job Router](/handbook/engineering/architecture/design-documents/runner_job_router/) (KAS Job Router Module)
will stream its own spans directly to DIP, using the same pattern as Runner.

Job Router spans would capture the [job state transitions](/handbook/engineering/architecture/design-documents/runner_job_router/#phase-3-full-job-orchestration):

- `job_pending`: Time waiting in queue
- `job_routing`: Capability fingerprint matching and runner selection
- `job_admitted`: Admission controller processing (instance → group → project)
- `job_assigned`: Final assignment to specific runner
- `job_running`: Duration of Runner execution phase

The architecture supports KAS streaming spans directly to DIP (KAS runs in the same infrastructure as DIP, so direct access is always available).

**Open question**: Should the `job_running` KAS span be the parent of the Runner's `job_execution` span? This would
create a clear hierarchy where Job Router spans wrap Runner spans, but requires KAS to pass its `span_id` to the
Runner as the `parent_span_id`.

### Phase 3: Rails integration

Rails will emit spans that capture the full job lifecycle from creation to completion. The `job_lifecycle` span
becomes the true root span, with Job Router and Runner spans as children.

**Rails spans**:

- `job_lifecycle`: Full job duration from `created` to final state (`success`, `failed`, `canceled`) - the root span
- `job_queued`: Duration from `created` to `pending` (time waiting to be picked up by the scheduler)
- `job_wrap_up`: Post-execution processing (status updates, downstream triggers)

**Implementation approach**:

Rails already has OpenTelemetry instrumentation. The `job_lifecycle` span would be created when the job is created
and completed when the job reaches a terminal state. The `job_queued` span captures the initial queue time before
the job becomes pending. The `trace_id` is passed to the Runner in the job payload, ensuring all spans share the
same trace.

### KAS telemetry module implementation

The KAS telemetry proxy is implemented as a new module with three components
([discussion](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/17980#note_3056411358)):

1. **gRPC endpoint**: Expose a gRPC endpoint to accept OTLP telemetry from Runner. This is straightforward
   given KAS's existing gRPC infrastructure.
1. **Authentication**: Validate runner token and job token. Requires a new internal REST endpoint in the Rails
   monolith, following the pattern established by the
   [Job Router internal API](https://gitlab.com/gitlab-org/gitlab/-/blob/master/lib/api/internal/ci/job_router.rb)
   ([discussion](https://gitlab.com/gitlab-org/gitlab/-/issues/589219#note_3070330639)):

   **Endpoint specification:**
   - **Route**: `POST /api/v4/internal/ci/telemetry/auth`
   - **Authentication**: Reuse `authenticate_gitlab_kas_request!` helper (verifies request is from KAS through
     `Gitlab-Kas-Api-Request` header containing a signed JWT)
   - **Request headers**:
     - `Gitlab-Kas-Api-Request`: KAS authentication JWT (verified by `authenticate_gitlab_kas_request!`)
     - `Gitlab-Agent-Api-Request`: The runner token (same header used by Job Router)
     - `Gitlab-Ci-Job-Token-Request`: The job token (JWT format - CI platform is migrating from
       `ci_builds.token_encrypted` to JWTs). Job ID is extracted from the JWT payload.
   - **Response**:
     - `204 No Content` on success, with `Cache-Control: private, max-age=<seconds>` header
       indicating how long KAS can cache the authentication result for this token pair
     - `401 Unauthorized` if tokens are invalid or job was not executed by this runner
   - **Validation**: Decode the job JWT, verify the job was/is being executed by the runner identified by the
     runner token.
   - **Grace period**: For jobs in a terminal state, allow a grace period for expired tokens to flush buffered spans.
     This can leverage `Ci::JobAuthFinder` with an optional grace period parameter for expired JWTs
     ([discussion](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/17980#note_3069246489)).
   - **Rate limiting**: New rate limit key `ci_telemetry_auth` scoped per runner, following the pattern in
     [`Gitlab::ApplicationRateLimiter`](https://gitlab.com/gitlab-org/gitlab/-/blob/master/lib/gitlab/application_rate_limiter.rb)

   KAS caches successful auth results per token pair using the `max-age` directive from the `Cache-Control`
   header, avoiding repeated requests during a telemetry stream.
1. **DIP forwarding**: Setup gRPC client to forward OTLP spans to DIP. Requires new config fields to read
   credentials from a file. DIP already accepts gRPC+proto OTEL format through the existing
   [OTEL Ingester](https://gitlab.com/gitlab-org/opstrace/opstrace/-/tree/main/go/cmd/tracing).

**Performance consideration**: Avoid unmarshaling the protobuf message body. KAS should forward the raw bytes
to DIP without parsing the span data - this avoids significant CPU overhead and memory allocations.
Authentication tokens are in gRPC metadata (headers), so KAS can validate authentication without touching
the message body.

**Firewall consideration**: For GitLab.com customers with self-managed runners behind firewalls, using the
KAS telemetry proxy may require firewall adjustments. `kas.gitlab.com` and `gitlab.com` resolve to different
IP addresses, so runners that can reach `gitlab.com` may not automatically be able to reach `kas.gitlab.com`.

Related work is tracked under the [PREP work item](https://gitlab.com/gitlab-org/architecture/readiness/-/work_items/13).

### Phase 4: Self-Managed and Dedicated deployment

The MVC targets GitLab.com using the existing company-wide DIP instance. Extending to Dedicated and Self-Managed
requires deploying DIP components (ingesters, NATS, exporters) in those environments.

**Data topology**: Each deployment type has its own isolated DIP and ClickHouse instance - telemetry data does not
cross deployment boundaries:

| Deployment | DIP Instance | ClickHouse | Data Isolation |
|------------|--------------|------------|----------------|
| GitLab.com | Company-wide shared instance | Shared (PRD) | Per-organization through `traversal_path` |
| Dedicated | Per-tenant instance | Per-tenant | Full tenant isolation |
| Self-Managed | Customer-deployed | Customer-deployed | Full instance isolation |

**Deployment approach**:

- **Dedicated**: Requires adding DIP components into
  [GET](https://gitlab.com/gitlab-com/gl-infra/gitlab-environment-toolkit)/[Instrumentor](https://gitlab.com/gitlab-com/gl-infra/gitlab-dedicated/instrumentor)
  to spin up DIP for each Dedicated instance.
- **Self-Managed**: DIP components will not be shipped into Omnibus. Self-managed deployment depends on
  [OAK (Omnibus Alternative Kit) delivery](/handbook/engineering/architecture/design-documents/selfmanaged_segmentation/)
  which enables faster shipping of these components and/or reuse of existing deployment tooling from GitLab.com.

### Phase 5: Aggregated metrics for alerting

To enable automated alerting on metric deviations (a stated goal), we'll need pre-aggregated data in ClickHouse.
The MVC stores raw telemetry rows, which works for ad-hoc queries but doesn't scale for continuous alert evaluation.

**Future approach**:

1. **Materialized Views**: Create ClickHouse materialized views that aggregate metrics at useful granularities:
   - Hourly/daily cache hit rates per project
   - p50/p95 span durations per span name and project
   - Rolling averages for trend detection

1. **Baseline tables**: Store computed baselines (for example, 7-day rolling averages) that alerts can compare against

1. **Alert integration**: Integrate with GitLab's existing alerting infrastructure or external systems (Prometheus Alertmanager, PagerDuty) to trigger notifications when:
   - Cache hit rate drops below threshold
   - Artifact upload times exceed baseline by X%
   - New span types appear (potential misconfiguration)

These alerting queries aggregate by `traversal_path` and `span_name`, making them independent of span nesting depth.
Full trace reconstruction with span hierarchies (using `trace_id`, `span_id`, `parent_span_id`) is a separate,
more complex use case - see [GitLab Observability Backend traces querying](https://gitlab.com/gitlab-org/opstrace/opstrace/-/blob/main/go/pkg/query-api/traces/traces.go)
for reference patterns if this becomes a requirement.

This aggregation strategy will be designed in detail when we implement the alerting goal post-MVC.

### Other future enhancements

#### CI job log correlation

The trace context (`trace_id`, `span_id`) included in telemetry spans enables future correlation with CI job logs.
OTLP defines three observability signals: **traces** (what we're building), **logs**, and **metrics**.
These signals can be correlated through shared trace context.

**Future scenario**: CI job log lines could be enriched with trace context during collection:

```json
{
  "timestamp": "2025-01-12T14:30:10.123Z",
  "severity": "INFO",
  "body": "Restoring cache from ruby-gems-a1b2c3d4...",
  "trace_id": "00000000000000000000000000003039",
  "span_id": "EEE19B7EC3C1B174"
}
```

This would enable:

- **Log-to-trace navigation**: Click a log line to see the span it belongs to
- **Trace-to-log drill-down**: From a slow `restore_cache` span, jump to its log output
- **Cross-signal queries**: "Show me logs for all failed `upload_artifacts` spans in this project"

This correlation is a natural extension once CI job logs are ingested into an OTLP-compatible system.

### Phase 8: AI agent integration

**Goal**: Enable GitLab Duo to provide intelligent CI/CD insights using telemetry data.

The MVC establishes the data foundation for AI-powered CI/CD optimization. The long-term vision involves a
three-layer integration:

1. **GraphQL API**: Expose aggregated telemetry metrics through GraphQL queries (for example, average artifact fetch duration,
   cache hit rates by project, slowest build stages). This provides a structured, permission-aware interface to
   ClickHouse telemetry data.

2. **GLQL integration**: Make telemetry metrics queryable through [GitLab Query Language (GLQL)](https://docs.gitlab.com/api/glql/).
   [GLQL compiles to GraphQL](/handbook/engineering/architecture/design-documents/glql/) queries, enabling users and
   AI agents to query CI telemetry without writing raw SQL. GLQL is currently Work Item-centric, but its
   [extensibility roadmap](/handbook/engineering/architecture/design-documents/glql/#key-extensibility-features) includes
   expanding to "CI/CD pipelines, deployment histories, user activity" - CI telemetry fits naturally into this vision.

3. **Duo Agent Platform**: Leverage GLQL through the [`run_glql_query` tool](https://gitlab.com/gitlab-org/modelops/applied-ml/code-suggestions/ai-assist/-/blob/main/duo_workflow_service/tools/run_glql_query.py)
   to enable AI-powered CI/CD analysis and recommendations. Adding CI telemetry to the GLQL schema makes it automatically
   available to [foundational agents](https://docs.gitlab.com/user/duo_agent_platform/agents/foundational_agents/).

**Example use cases**:

- *"Why is my pipeline slow?"* → Duo queries telemetry to identify the slowest stages and suggests optimizations
- *"How can I improve my cache hit rate?"* → Duo analyzes cache patterns and recommends key adjustments
- *"What changed since last week?"* → Duo compares telemetry across time ranges to identify regressions
- *"Which projects have the worst artifact upload times?"* → Duo aggregates across projects for organizational insights

**Implementation path**:

The integration follows the existing DAP architecture:
`DAP → run_glql_query tool → GLQL API (POST /api/v4/glql) → GLQL compiler → GraphQL → GitLab data`

Steps required:

1. Extend the GraphQL schema with CI telemetry types and resolvers that query ClickHouse
2. Add GLQL syntax support for telemetry queries
3. Coordinate with the Analytics and AI teams on query patterns

Once CI telemetry is exposed through GraphQL/GLQL, Duo agents can automatically leverage it through the existing
`run_glql_query` tool without additional AI-specific integration work.

## Design Decisions

The following questions have been resolved during design review:

| Decision | Resolution | Rationale |
|----------|------------|-----------|
| **CI Function limit per job** | No limit for MVC | CI Functions map to existing build stages which are already unbounded. Monitor in production and introduce limits only if needed. |
| **KAS availability for self-managed** | Telemetry unavailable if KAS disabled | KAS is enabled by default. Phase 4 scope; no alternative path needed for the uncommon case of disabled KAS. |
| **Capability fingerprint as metadata** | Yes, include in Phase 2 | Available in job payload, enables valuable queries like "which capability groups have slow cache restores?" |
| **DIP timeline** | Tracked in [Platform Insights issue #124](https://gitlab.com/gitlab-org/analytics-section/platform-insights/core/-/issues/124) | ~3 weeks from prioritization |
| **Telemetry coverage measurement** | Use Service Ping | Report ratio of jobs with telemetry spans vs total jobs completed in a given period. |
| **Memory management for spans** | Non-issue with gRPC streaming | Spans are streamed as CI Functions complete, not accumulated in memory. |
| **Resource usage metrics** | Yes, post-MVC using "span filters" | Collected by step-runner through Platform Services plugins; environment-specific (Docker API, Kubernetes Metrics Server, `/proc` parsing). See [Step-runner telemetry integration](#step-runner-telemetry-integration). |
| **Authentication grace period TTL** | Fixed at 60 seconds, not configurable | Allows buffered spans to flush after job completion. Uses `Ci::JobAuthFinder` with grace period parameter for expired JWTs ([discussion](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/17980#note_3069246489)). |
| **Clock synchronization** | Trust durations and parent-child relationships | CI Functions can be delegated to step runners on different hosts with clock drift. Based on [Jaeger prior art](https://github.com/jaegertracing/jaeger/issues/722):<br/>• Trust durations from monotonic clocks<br/>• Use `trace_id`/`span_id`/`parent_span_id` for hierarchy, not timestamp ordering<br/>• Accept visual oddities in trace UIs<br/>• Leverage backend clock skew adjusters |

## Open Questions

The following questions (non-exhaustive) need team discussion before finalizing the design.

### Runner Core

1. **Runner implementation approach** (MVC): How should telemetry collection integrate with existing Runner code?
   The Runner already tracks section timing for trace output (`common/build_section.go`). Key decisions:
   - Extend existing section tracking vs. separate telemetry collection
   - Custom executor support: Where should telemetry submission code live to prevent custom executors
     from pushing arbitrary data? (The code should be in the Runner core, not executor-controlled)

   *Note: Memory management for span accumulation is not a concern since we use gRPC streaming.*

### Platform Insights

1. **ClickHouse JSON columns for MVC** (GitLab.com only): Could we use ClickHouse's native JSON
   column support instead of denormalized columns? This would remove the need for custom processors in
   the OTEL Collector/Ingester pipeline, since span attributes could be stored as JSON and queried directly.
   However, type hints (which guarantee specific paths get sub-columns) are essentially declaring your
   schema upfront, which is a form of denormalization. Whether this provides meaningful advantages over
   the MV approach requires evaluation with our expected query patterns.
   **Update**: Per [ClickHouse team feedback](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/17980#note_3074541693),
   currently supported versions are CH 23, 24, and 25 (CH 23 being phased out in the next major release).
   The ClickHouse [JSON type](https://clickhouse.com/docs/sql-reference/data-types/newjson), which
   [stores the most frequently used paths as native sub-columns](https://clickhouse.com/docs/sql-reference/data-types/newjson#handling-paths-with-shared-data-structure), is only
   [production-ready from **ClickHouse v25.3**](https://clickhouse.com/docs/sql-reference/data-types/newjson).
   A schema difference for GitLab.com only is feasible short-term; CH 25 as the minimum version is
   targeted for GitLab 19.0. This aligns with the Self-Managed/Dedicated deployment timeline (Phase 4),
   which is not expected before GitLab 19.0.

### Observability

1. **Trace ID coordination with GitLab Observability** (post-MVC): GitLab Observability's
   [pipeline export](https://docs.gitlab.com/operations/observability/#automatic-cicd-pipeline-instrumentation)
   generates its own `trace_id` using `SecureRandom.hex(16)`. CI Job Telemetry derives `trace_id` from the job ID.
   For true correlation between the two systems, they would need to use the same trace ID. Should GitLab Observability
   adopt the job-derived trace ID, or should both systems coordinate on a shared trace context?

1. **Overlap with GitLab Observability pipeline export** (post-MVC): GitLab Observability already exports pipeline
   and job spans when pipelines complete (through `GITLAB_OBSERVABILITY_EXPORT`). Once CI Job Telemetry includes
   Rails `job_lifecycle` spans (Phase 3), there may be redundant data. Should GitLab Observability continue
   exporting pipeline/job spans independently, or should it rely on CI Job Telemetry for this data?

## References

- Epic: [Build scalable CI job telemetry reporting](https://gitlab.com/groups/gitlab-org/quality/analytics/-/epics/22)
- Related: [Pipeline Insights epic #11835](https://gitlab.com/groups/gitlab-org/-/epics/11835)
- [GitLab Runner Job Router](/handbook/engineering/architecture/design-documents/runner_job_router/) - KAS-based intelligent job routing with capability fingerprinting
- [Data Insights Platform](/handbook/engineering/architecture/design-documents/data_insights_platform/)
- [Self-Managed Segmentation (OAK)](/handbook/engineering/architecture/design-documents/selfmanaged_segmentation/) - Omnibus Alternative Kit for self-managed deployment
- [GitLab Observability](https://docs.gitlab.com/operations/observability/) - Automatic CI/CD pipeline instrumentation using `GITLAB_OBSERVABILITY_EXPORT`
- [OTEL Ingester](https://gitlab.com/gitlab-org/opstrace/opstrace/-/tree/main/go/cmd/tracing) (GitLab Observability)
- [ClickHouse Exporter](https://gitlab.com/gitlab-org/opstrace/opstrace/-/blob/main/go/pkg/otel/exporter/gitlabobservabilityexporter/exporter_traces.go) (GitLab Observability)
- [Platform Services spike](https://gitlab.com/gitlab-org/gitlab-runner/-/work_items/39216) - Plugin-based services for step-runner
- [Runner Technical Vision](https://gitlab.com/gitlab-com/content-sites/handbook/-/merge_requests/18194) - Long-term Runner architecture direction
- [Fleeting metrics](https://gitlab.com/gitlab-org/fleeting/fleeting/-/merge_requests/16) - Resource metrics collection for autoscaling

---

## Changelog (temporary, remove before merging)

<details>
<summary>Major direction changes during review</summary>

1. **OTLP over custom JSON**: Changed from custom JSON payload format to OpenTelemetry Protocol (OTLP) with JSON encoding for industry-standard span hierarchy and future observability integration.

1. **Resource abstraction**: Added generic `resource_type`, `resource_key`, `resource_operation`, `resource_hit` columns to handle diverse CI Functions (cache, artifacts, images, repositories) without function-specific metadata fields.

1. **Separate sync service**: Changed from extending `CiFinishedBuildsSyncService` to a new `CiFinishedBuildsTelemetrySyncService` called by the parent service for better separation of concerns. *(Superseded by #8)*

1. **`traversal_path` column**: Added Siphon-like hierarchy de-normalization to enable org/group/project level reporting in ClickHouse.

1. **`spans` column**: Renamed PostgreSQL column from `functions` to `spans` to align with OTLP terminology and support future data sources like Job Router. *(Superseded by #8)*

1. **Data Insights Platform consideration**: Added as open question - potential alternative to PostgreSQL staging that would use DIP's ingester → NATS → enricher → ClickHouse pipeline. Updated with feedback from the Platform Insights team: DIP is production-ready and an implementation of the OTEL ingester and ClickHouse exporter already exists from their previous work on Opstrace.

1. **Alerting goal**: Added goal for automated alerting when metrics deviate from baselines, with future considerations section on aggregated metrics strategy.

1. **Data Insights Platform adopted**: Replaced PostgreSQL staging approach with DIP pipeline. Workhorse acts as proxy to OTEL Ingester to avoid firewall issues for self-managed runners. Removed PostgreSQL schema and sync service sections.

1. **Runner and trace context**: Added `runner_id`, `runner_manager_system_xid`, `trace_id`, `span_id`, and `parent_span_id` columns to ClickHouse schema. Trace context enables reconstructing span hierarchies for CI Functions DAG execution.

1. **CI Functions terminology**: Renamed "CI/CD Functions" to "CI Functions" per Cameron's feedback. Added context about DAG execution model and automatic telemetry context propagation for custom metrics.

1. **Resource usage open question**: Added open question about capturing resource consumption metrics (CPU, memory, disk I/O) to identify bottlenecks and optimization opportunities.

1. **Fabio's feedback incorporated**:
   - Expanded goals to include AI agent optimization opportunities (bottlenecks, parallelization, cache hits, cost reduction)
   - Clarified multiple telemetry sources architecture (Rails, Job Router, Runner)
   - Added trace context coordination discussion (Rails initializing trace ID for multi-source correlation)
   - Added data access row to Observability comparison table (SigNoz UI vs. direct ClickHouse)
   - Added custom executor consideration to Runner implementation open question

1. **System-level metrics integration**: Aligned with [Epic &22](https://gitlab.com/groups/gitlab-org/quality/analytics/-/epics/22) requirements:
   - Added `status` column (`success`/`failed`/`skipped`) to track span outcomes
   - Added `retry_count` column for operations that support retries (cache, artifacts), sourced from `ci.operation.retry_count` attribute
   - Added "Metadata attributes by function type" table documenting extended attributes:
     - Git operations: `ci.git.depth`, `ci.git.filter`, `ci.git.strategy`
     - Cache operations: `ci.cache.size_bytes`
     - Artifact operations: `ci.artifact.size_bytes`, `ci.artifact.type`
   - Added `ci.operation.*` namespace for operation-level attributes (`ci.operation.retry_count`, `ci.operation.error_message`)
   - Updated data transformation example to show failed span with error in metadata

1. **ClickHouse schema optimizations**:
   - Added compression codecs based on [preliminary research](https://gitlab.com/gitlab-org/analytics-section/siphon/-/issues/172)
   - Removed `finish_time` column (end time = `start_time + duration_ms`)
   - Changed ORDER BY from `(project_id, ...)` to `(traversal_path, ...)` for efficient namespace hierarchy queries
   - Updated rate limiting to allow multiple requests per job per source (Runner, Job Router, Rails) with streaming support
   - Clarified alerting queries are independent of span nesting depth

1. **CI job log correlation**: Added future consideration for correlating telemetry spans with CI job logs through shared trace context (`trace_id`, `span_id`)

1. **Job Router alignment**:
   - Updated span hierarchy to align with Job Router state machine (`pending → routing → admitted → assigned → running`)
   - Fixed Job Router link to point to KAS Job Router Module design document
   - Clarified that Job Router submits telemetry directly to Workhorse (parallel to Runner)
   - Added open question about capturing capability fingerprint as telemetry metadata

1. **Pivot to gRPC streaming**:
   - Changed from HTTP batch endpoint to gRPC streaming for real-time telemetry collection
   - Spans streamed as CI Functions complete, not batched at job end
   - Both Runner and Job Router (KAS) stream through Workhorse to DIP
   - Updated sequence diagram to show streaming flow from both sources
   - Removed "real-time streaming" from non-goals (now a core feature)
   - Updated rate limiting for streaming (per-span limits vs. per-request)

1. **Cross-team dependencies and scope**:
   - Added "Scope and Phases" section with MVC scope and post-MVC phases
   - Added "Cross-Team Dependencies" table listing teams, responsibilities, blocking status
   - Clarified Platform Insights scope: company-wide DIP instance, existing OTEL Ingester and ClickHouse Exporter components
   - Clarified Workhorse auth: user authentication handled by Workhorse before forwarding to DIP
   - Added Workhorse implementation scope section
   - Simplified Self-Managed and Dedicated section (to be expanded by Platform Insights team)

1. **Trace context coordination as design decision**:
   - Added "Multi-source trace coordination" subsection under Design and implementation details
   - Rails initializes trace context when job becomes pending, passes to Runner in job request payload
   - Enables all sources to reference the same trace ID for unified traces
   - Removed from Open Questions (now a firm design decision)

1. **Document structure improvements**:
   - Promoted "Scope and Phases" and "Cross-Team Dependencies" to top-level sections

1. **Replace Workhorse with KAS as telemetry proxy**:
   Address gRPC subpath routing limitation - gRPC clients cannot prepend a subpath to service paths
   (for example, `/gitlab/a.b.c.Service/Method`).
   KAS provides WebSocket encapsulation for subpath installations (production-proven with agentk).
   Additional benefits: Runner Core team owns both Runner and KAS, and KAS supports future multiplexer architecture.

1. **Step-runner telemetry integration** (based on @josephburnett feedback):
   - Added `FollowSpan()` API pattern for step-runner to Runner span streaming
   - Added span filters through Platform Services for resource metrics enrichment
   - Documented plugin-based approach for environment-specific metrics (Docker, Kubernetes, shell)
   - Added references to Platform Services spike, Runner Technical Vision, and Fleeting metrics MR

1. **KAS-first approach for MVC** (based on @josephburnett and @vtak feedback):
   - Changed from "Direct to DIP" MVC shortcut to KAS proxy from the start
   - Rationale: Runner ↔ KAS plumbing already exists through Job Router, single integration point simplifies architecture
   - KAS telemetry proxy moved from Phase 4 to MVC blocking dependency
   - Updated architecture diagram, telemetry routing, MVC scope, and cross-team dependencies
   - Simplified authentication model: KAS handles auth from day one, no network isolation fallback
   - Restructured Phase 4 to focus on Self-Managed/Dedicated DIP deployment only

1. **Closed open questions**:
   - Added "Design Decisions" section documenting resolved questions
   - CI Function limit: No limit for MVC, monitor in production
   - KAS availability for self-managed: Telemetry unavailable if KAS disabled (Phase 4 scope)
   - Capability fingerprint: Yes, include in Phase 2
   - DIP timeline: Tracked in Platform Insights issue
   - Telemetry coverage: Use Service Ping
   - Memory management: Non-issue with gRPC streaming
   - Resource usage metrics: Yes, post-MVC using span filters (per @josephburnett feedback)

1. **JWT-based job token authentication** (per @fabiopitino feedback):
   - Updated auth endpoint spec to note job tokens are migrating to JWT format
   - Grace period for expired tokens can leverage `Ci::JobAuthFinder` with optional grace period parameter
   - Removed Redis key approach from open questions (JWT expiry handles this)

1. **Harmonized auth endpoint with Job Router pattern** (per @timofurrer feedback):
   - Changed endpoint path from `/api/v4/internal/jobs/verify_telemetry_auth` to `/api/v4/internal/ci/telemetry/auth`
   - Reuse `authenticate_gitlab_kas_request!` helper for KAS authentication
   - Use `Gitlab-Agent-Api-Request` header for runner token (same as Job Router)
   - Added new `Gitlab-Ci-Job-Token-Request` header for job JWT

1. **Authentication grace period**: Fixed TTL at 60 seconds (not configurable), using `Ci::JobAuthFinder` with grace period.

1. **Clock synchronization approach** (based on [Jaeger prior art](https://github.com/jaegertracing/jaeger/issues/722)):
   - Trust durations (monotonic clocks), use parent-child relationships for hierarchy
   - Accept that clock drift may cause visual oddities in trace UIs
   - Leverage backend clock skew adjusters

1. **Phase 8 - AI agent integration**:
   - Added new phase for GitLab Duo integration through DAP → `run_glql_query` → GLQL API → GraphQL pipeline
   - Documented example use cases (pipeline optimization, cache analysis, regression detection)
   - Referenced GLQL architecture and Duo Agent Platform foundational agents

1. **Expanded Alternative Solutions** (per @ash2k feedback):
   - Added Alternative 4: OTLP/HTTP instead of gRPC - simpler transport, works through proxies/Cloudflare
   - Added Alternative 5: Off-the-shelf OTEL backends (OTEL Collector, Jaeger, Tempo) - documented tradeoffs around schema control and operational ownership
   - Added Alternative 6: ClickStack - serious contender with current CH versions (Map queries,
      MVs), further simplified with CH 25.3+ JSON type. Main open concerns are authentication
      (OTEL Collector lacks native GitLab token validation) and operational ownership

</details>
