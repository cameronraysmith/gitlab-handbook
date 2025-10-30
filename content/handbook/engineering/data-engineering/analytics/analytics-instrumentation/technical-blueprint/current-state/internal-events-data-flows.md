---
title: Internal Events Data Flows
description: "Documentation of internal data flows across different deployment types"
---

## Overview

The data flow varies based on the following factors:

**Deployment Types:**

- **Self-Managed**: Customer-hosted GitLab instances
- **GitLab Dedicated**: Single-tenant cloud instances managed by GitLab
- **GitLab.com (SaaS)**: Multi-tenant cloud offering

**Services:**

- **GitLab Monolith**: Core GitLab application and primary service
- **AI Gateway**: Service handling AI-powered features and requests
- **GitLab Language Server**: Language support and code intelligence service
- **Switchboard**: Service that allows GitLab Dedicated customers to manage their tenant environments

## Self-Managed Instance Data Flow (GitLab Monolith)

The following sequence diagram shows how Internal Events data flows from feature usage to the data warehouse for self-managed GitLab instances:

```mermaid
sequenceDiagram
    participant User as User
    participant Monolith as GitLab Monolith
    participant Gateway as AWS Internet Gateway
    participant Collector as Snowplow Collector
    participant Kinesis as AWS Kinesis
    participant Enricher as Snowplow Enricher
    participant Iglu as GitLab Iglu Schema
    participant Firehose as AWS Firehose
    participant Lambda as AWS Lambda
    participant S3 as AWS S3
    participant SQS as Amazon SQS
    participant Snowpipe as Snowpipe
    participant Snowflake as Snowflake

    User->>Monolith: Interact with GitLab features
    Monolith->>Monolith: Execute track_event() calls<br/>(Ruby) or trackEvent() calls (JS)
    Monolith->>Gateway: Send JSON payload to<br/>snowplow.trx.gitlab.net
    Gateway->>Collector: Route to autoscaling group<br/>running collector VMs
    Collector->>Collector: Validate event payload
    Collector->>Kinesis: Route to "good events" or<br/>"bad events" streams
    Kinesis->>Enricher: Consume good events via<br/>second autoscaling group
    Enricher->>Iglu: Refer to schema repository
    Iglu->>Enricher: Return schema for enrichment
    Enricher->>Kinesis: Send enriched events
    Kinesis->>Firehose: Consume enriched events
    Firehose->>Lambda: Process events
    Lambda->>S3: Store events in bucket
    S3->>SQS: Send notification for new file
    SQS->>Snowpipe: Trigger data ingestion
    Snowpipe->>S3: Read data from bucket
    Snowpipe->>Snowflake: Load data into warehouse
```

### Data Flow Explanation

Internal events tracking requires GitLab 18.0+ and customer opt-in for self-managed instances.

**Event Generation**: User interactions with instrumented features trigger `track_event()` calls in Ruby or `trackEvent()` calls in JavaScript (which wrap the Ruby method via API).

**Collection**: Events are sent as JSON payloads to the Snowplow collector at `snowplow.trx.gitlab.net`. The endpoint is configured as an AWS Internet Gateway that routes traffic to an autoscaling group running Snowplow collector VMs.

**Validation & Routing**: The collector validates payloads and routes them to AWS Kinesis streams - "good events" for valid data and "bad events" for invalid data.

**Enrichment**: A second autoscaling group running Snowplow enricher VMs consumes good events from Kinesis, references the GitLab Iglu schema repository for validation and enrichment, then sends processed events back to Kinesis.

**Storage Pipeline**: AWS Firehose consumes enriched events, Lambda functions process them, and data is stored in S3 buckets.

**Data Warehouse**: Amazon SQS notifications trigger Snowpipe when new files arrive in S3, which then loads the data into Snowflake for analytics.
