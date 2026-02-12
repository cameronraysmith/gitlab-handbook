---
title: SDLC Graph Indexing Architecture
description: A high-level guide to how GitLab SDLC events are indexed into a queryable knowledge graph.
---

## Overview

The SDLC (Software Development Life Cycle) Graph, also known as the Namespace Graph, provides a queryable view of the interconnected entities and events within a GitLab namespace. It captures the relationships between projects, issues, merge requests, CI/CD pipelines, vulnerabilities, and more.

This document outlines the architecture of the indexing process, which functions as a large-scale ETL (Extract, Transform, Load) pipeline. This pipeline is designed to process a continuous stream of events from GitLab's production environment and transform them into a graph structure that can be efficiently queried by AI agents and other services.

## The SDLC Indexing Service ETL Pipeline

The indexing process is fundamentally an ETL pipeline that takes data from GitLab's primary PostgreSQL database and loads it into our OLAP database (like ClickHouse) after processing and transformation in a data lake.

```mermaid
flowchart TD
    subgraph Extract
        A[GitLab PostgreSQL] -- Logical Replication --> B[Siphon]
        B -- CDC Events --> C[NATS JetStream]
    end

    subgraph Transform
        C -- Streams --> CL{ClickHouse Datalake}
        CL -- Arrow Streaming --> H[gkg-server indexer]
    end

    subgraph Load
        H -- Nodes & Edges --> I[ClickHouse Graph DB]
    end

    subgraph Query
        J[gkg-server webserver]  -- JSON DSL Queries --> QE[Query Engine]
        QE -- Cypher Queries --> I
    end
```

### 1. Extract: Capturing Change Data with Siphon

The pipeline begins with **Siphon**, GitLab's in-house Change Data Capture (CDC) service written in Go. Its sole responsibility is to reliably replicate data from a PostgreSQL database to a NATS JetStream topic.

#### Siphon's Architecture

Siphon operates on a producer/consumer model, but for the purpose of the Knowledge Graph's ETL pipeline, we are primarily concerned with the **Siphon Producer**.

```mermaid
flowchart LR
    subgraph PostgreSQL
        direction LR
        A[Primary DB]
        B[Replica DB]
    end

    subgraph "Siphon Producer"
        direction TB
        C[Replication Manager]
        D[Snapshot Manager]
        E[NATS Publisher]
    end

    F[NATS JetStream]

    A -- Manages Publication --> C
    B -- Logical Replication Stream --> C
    B -- Initial Data Snapshot --> D
    C -- CDC Events --> E
    D -- Snapshot Data --> E
    E -- Protobuf Messages --> F
```

- **Replication Manager**: This is the primary component that connects to a PostgreSQL logical replication slot. It uses the `pgoutput` plugin to decode the Write-Ahead Log (WAL) into a stream of logical changes (inserts, updates, deletes). It's responsible for managing the replication slot and acknowledging the WAL position to the database, ensuring that processed data is not sent again.

- **Snapshot Manager**: To bootstrap the data lake, Siphon must first perform an initial, full copy of the existing data. The Snapshot Manager handles this by running `COPY` commands against the tables to be replicated. To avoid impacting the primary database, this snapshot can be configured to run against a separate read-replica (`snapshot_database`). *This aspect is critical to Knowledge Graph to enable backfilling of the data lake in the event of schema migrations, data corruption, or other issues*.

- **NATS Publisher**: Both the live replication events and the initial snapshot data are converted into a standardized protobuf format (`LogicalReplicationEvents`) and published to NATS JetStream.

- **Configuration-driven**: Siphon is configured via a YAML file that specifies the database connections, replication slot names, and, most importantly, a `table_mapping`. This mapping defines which tables to watch and which NATS subject to publish their changes to. This allows for precise control over what data enters the pipeline.

    ```yaml
    table_mapping:
      - table: issues
        schema: public
        subject: issues
      - table: merge_requests
        schema: public
        subject: merge_requests
    ```

By using Siphon, the Knowledge Graph's indexing pipeline is cleanly decoupled from the production PostgreSQL database. It receives a reliable, real-time stream of data changes without imposing a significant load on the source system.

### 2. Transform: Shaping Data in the Lake

The CDC events from NATS are consumed and written into ClickHouse, which allows for batch processing, historical analysis, and schema evolution.

#### ClickHouse as the Data Lake

**ClickHouse** is GitLab's standard OLAP (Online Analytical Processing) database, chosen for its high performance on large-scale analytical queries.

- **Ingestion**: A dedicated consumer reads the NATS streams and writes the data into corresponding tables in ClickHouse. To handle the high volume of writes, events are batched before being inserted. This is crucial for ClickHouse's `MergeTree` engine family, which performs best with fewer, larger inserts rather than many small ones.
- **Streaming Data Handling**: The batching mechanism is key to handling the stream of events without overwhelming memory or the database. Data is accumulated in memory or a local buffer by the consumer, and flushed to ClickHouse periodically or when a certain batch size is reached.
- **Raw Data Tables**: The initial landing zone in ClickHouse consists of raw tables that mirror the structure of the PostgreSQL source tables. These raw tables store the CDC events in their original form.

#### Graph Schema Design

We transform the data from ClickHouse to a graph-like format by designing a set of tables:

- **Nodes**: Each node type maps to a ClickHouse table using the ReplacingMergeTree engine. Tables are prefixed with `gl_` to denote GitLab entities (e.g., `gl_projects`, `gl_work_items`, `gl_merge_requests`). Each node table contains:
  - A unique identifier (typically the primary key from the source table)
  - The traversal path (e.g. `1/9970/../`) for namespace-scoped entities
  - Core attributes relevant to that entity type
  - System columns: `_version` (DateTime64 used for merge-tree ordering) and `_deleted` (Bool for soft deletes)

- **Edges**: All edges live in a single `gl_edges` table, also using `ReplacingMergeTree`. Each row contains:
  - `source_id` and `source_kind` identifying the source node
  - `relationship_kind` describing the edge type (e.g. `AUTHORED`, `IN_PROJECT`, `CONTAINS`)
  - `target_id` and `target_kind` identifying the target node
  - `_version` and `_deleted` system columns, same as for nodes

#### Transformation and Loading Logic

The transformation from datalake to the graph schema is handled by the ETL Indexer, a Rust-based pipeline that converts datalake rows into graph nodes and edges.

##### Core components

- `gkg-server`: A single Rust binary that runs in several operational modes: **indexer** (the ETL engine that consumes NATS messages and transforms data), **webserver** (REST + gRPC + MCP interface for querying the Knowledge Graph), **dispatcher** (cron-triggered job publisher that checks which namespaces need indexing), and **health-check**.
- `ontology`: A Rust crate containing YAML-based schema definitions for the Knowledge Graph's node types, edge types, and their ETL configurations. These definitions are embedded into the binary at compile time.
- `NATS JetStream`: The message broker for indexing job orchestration.
- `NATS KV`: The key-value store for distributed locking.
- `ClickHouse`: The OLAP database, used both as the datalake (source) and the graph database (destination).
- `PostgreSQL`: The main OLTP database for GitLab.

##### Data storage

The Knowledge Graph data is stored in a separate ClickHouse database.

- For `.com` this will probably be in a separate instance.
- For small dedicated environments and self-hosted instances, this can be done in the same instance as the main ClickHouse database. This choice ultimately depends on what the operators think is best for their environment.

##### Namespace Knowledge Graph access detection

The first step is to detect which top-level namespaces have access to the Knowledge Graph. This can be done following an approach similar to the one used for Zoekt, where they have a `zoekt_enabled_namespaces` tables that stores the namespaces that are enabled for Zoekt.

We will create a similar table for the Knowledge Graph in the main PostgreSQL database, called `knowledge_graph_enabled_namespaces`, which will store the namespaces that are enabled for the Knowledge Graph and various metadata about the namespaces. This table will then be replicated into ClickHouse database for the Knowledge Graph.

```sql
-- PostgreSQL
CREATE TABLE knowledge_graph_enabled_namespaces (
    id UUID PRIMARY KEY,
    root_namespace_id UUID NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    active BOOLEAN NOT NULL DEFAULT FALSE,
    ...
);

-- ClickHouse (replicated via Siphon, so prefixed with siphon_)
CREATE TABLE siphon_knowledge_graph_enabled_namespaces (
    id UUID PRIMARY KEY,
    root_namespace_id UUID NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    active BOOLEAN NOT NULL DEFAULT FALSE,
    _siphon_replicated_at TIMESTAMP NULL,
    _siphon_deleted BOOLEAN NOT NULL DEFAULT FALSE,
    ...
);
```

If the table is not present, we will assume that no namespaces have access to the Knowledge Graph.

```sql
--- ClickHouse
SELECT * FROM siphon_knowledge_graph_enabled_namespaces;
```

##### NATS JetStream and KV orchestration

**Indexing job creation**

The `gkg-server` dispatcher mode publishes indexing jobs. A cron job runs the dispatcher periodically; it queries the enabled namespaces from the datalake and publishes indexing requests to NATS JetStream.

Rather than splitting jobs by initial vs. incremental, the system splits them by scope: **global** entities (like users and organizations, which exist outside any single namespace) and **namespaced** entities (like projects, issues, and merge requests, which belong to a namespace hierarchy). The distinction between initial and incremental indexing is handled transparently through watermarks — a namespace that has never been indexed simply has no prior watermark, so all data is fetched.

NATS JetStream stream: `GKG_INDEXER`

NATS JetStream subjects:

- `sdlc.global.indexing.requested`
- `sdlc.namespace.indexing.requested`

**Picking up an indexing job**

NATS JetStream ensures that each message is delivered at least once. If a worker fails to process a message, it gets redelivered to another worker. To prevent duplicate processing, the dispatcher acquires a lock in the NATS KV store before publishing each job.

NATS KV bucket: `indexing_locks`

- Global lock key: `global`
- Namespace lock key: `namespace.{namespace_id}`
- TTL: 5 minutes

If the lock already exists, the dispatcher skips that namespace and moves on.

**Completing an indexing job**

When a handler finishes processing, it updates the watermark in the graph database and deletes the lock from the NATS KV store. The watermark records the timestamp up to which data has been indexed, so the next run picks up only what changed since then.

```sql
-- ClickHouse (graph database)
CREATE TABLE global_indexing_watermark (
    id UInt8 DEFAULT 1,
    watermark DateTime64(6, 'UTC'),
    _version DateTime64(6, 'UTC') DEFAULT now64()
) ENGINE = ReplacingMergeTree(_version) ORDER BY (id);

CREATE TABLE namespace_indexing_watermark (
    namespace Int64,
    watermark DateTime64(6, 'UTC'),
    _version DateTime64(6, 'UTC') DEFAULT now64()
) ENGINE = ReplacingMergeTree(_version) ORDER BY (namespace)
  PRIMARY KEY(namespace);
```

**Handling errors**

If the handler encounters an error during processing, the entire batch for that handler is considered failed. The NATS message is nacked, which causes it to be redelivered for retry. There is no partial-success state — a handler either completes all its entity pipelines or none of them.

If the worker fails unexpectedly (e.g. the process crashes), the KV lock eventually expires and the dispatcher will re-publish the job in the next cycle. This leverages eventual consistency, which is acceptable since we are not aiming for real-time data.

##### ETL

**Data transformation**

The `gkg-server` indexer queries the ClickHouse datalake and transforms the results into the graph schema. Each entity type's extraction query, field mappings, and enum conversions are defined in the ontology YAML files, which are embedded in the binary.

For namespace-scoped entities, the query filters by `traversal_path` (a hierarchical path like `1/9970/`) using a prefix match, combined with a watermark window:

```sql
--- ClickHouse (datalake)
SELECT
    id,
    author_id,
    created_at,
    state,
    title,
    traversal_path
FROM siphon_work_items
WHERE startsWith(traversal_path, {traversal_path:String})
  AND _siphon_replicated_at > {last_watermark:String}
  AND _siphon_replicated_at <= {watermark:String}
```

For global entities (like users), the query only filters by the watermark window, without any namespace scoping.

Query results are streamed as Apache Arrow batches from ClickHouse, then run through DataFusion for in-memory transformation (field renaming, enum mapping via CASE expressions, system column injection). The transformed batches are written to the graph database using Arrow IPC format inserts. This streaming approach keeps the memory footprint low regardless of result set size.

The two watermark parameters (`last_watermark` and `watermark`) define a time window that captures all changes since the previous indexing run. For a namespace that has never been indexed, `last_watermark` defaults to the Unix epoch, effectively fetching all historical data. This means the same query handles both initial and incremental indexing — the only difference is the watermark range.

**Data deletion**

Entities deleted in the source database are marked with `_siphon_deleted = true` in the datalake. The indexer passes this through as the `_deleted` column in the graph database. Both nodes and edges carry this flag.

Because the graph tables use the `ReplacingMergeTree` engine, when a row is inserted with `_deleted = true`, the merge process will treat it as a tombstone and remove the row during the next background merge. This handles the physical cleanup automatically at the ClickHouse level.

The full deletion strategy is still to be determined, particularly around detecting and propagating deletions from the datalake to the graph, and handling cascading deletes.

##### Zero-downtime schema changes

**Main PostgreSQL to Lake**

The Knowledge Graph indexer needs to account for schema changes in the main ClickHouse database that serves as the datalake. Tables may gain new columns, have columns renamed or dropped, etc. If the indexer's queries reference columns that no longer exist, it will cause failures in production.

The schema is defined in YAML ontology files. Each node definition specifies which source table and columns to read from, along with metadata like integer-to-enum mappings (for example, work item state: `1 = opened`, `2 = closed`). The ontology is received at runtime, and the indexer derives the necessary graph database migrations from it — adding tables, columns, or modifying schemas as needed. The full orchestration strategy for how these migrations are applied and coordinated across environments is still to be determined.

**Lake to Graph**

The Knowledge Graph schema is declared in the ontology YAML files and loaded by `gkg-server` at runtime. The schema needs to be versioned and the migrations need to be applied to the Knowledge Graph database.

The schema will need to be backward compatible with the previous version until the schema migration is complete for every namespace. A migration will be considered complete when all the data has been migrated or back-filled to the new schema.

There are multiple type of schema changes we will need to account for:

**New node/relationship type**

If we need to add a new entity type to the Knowledge Graph, we create a new table to the database and add the new entity type to the schema. The table will be filled on the next indexing job for the namespace.

```sql
CREATE TABLE database_b.<table_name> (
    id UUID PRIMARY KEY,
    ...
);
```

**New/Drop column**

If we need to add a new column to an existing entity type, we add the new column to the schema and the table. The column will be filled on the next indexing job for the namespace.

```sql
ALTER TABLE database_b.<table_name> ADD COLUMN <column_name> <column_type>;
ALTER TABLE database_b.<table_name> DROP COLUMN <column_name>;
```

**Major re-structure of an existing entity type**

If we introduce a change to a table that is not backward compatible or may cause downtime, we will use multi-step migration process which will be handled by the `gkg-server` indexer.

We will start by creating a shadow table with the new schema. This shadow table will be backfilled with the data from the existing table. The previous table will still be available and used to serve queries. Once the shadow table is backfilled, we will `EXCHANGE` the shadow table to the new table name and drop the previous table.

**Initial schema creation**

The initial schema creation can be handled by the `gkg-server` indexer or in the CI/CD pipeline via a custom migration tool which will be responsible for creating the schema.

**Schema updates**

The schema updates will be handled by the `gkg-server` indexer or in the CI/CD pipeline via a custom migration tool which will be responsible for applying the schema changes to the database. The indexer will then be responsible for backfilling the data to the new schema on the next indexing job for the namespace.

**Schema update coordination**

When indexing requires a schema update, we need to coordinate the schema update to the `gkg-server` webserver so it can refresh its schema cache. The webserver receives the ontology and uses it to understand the current graph schema. We will use NATS KV to coordinate the schema update process. When a migration is complete for a namespace, we will use NATS KV subscriptions from the webserver to invalidate the schema version for the namespace. This will trigger a schema refresh and the subsequent queries will use the new schema version.

The system will not perform any breaking action on the schema until all namespaces have been migrated to the latest version.

**Closing notes**

There is obviously a lot of complexity involved in writing the ETL pipeline in Rust. It requires significant code to be written and maintained, along with component orchestration to ensure robustness at scale.

However, we chose this approach instead of the SQL-based ETL because of the significant limitations identified with that method. The SQL approach offers limited control over data refreshing. Using a separate ClickHouse instance could cause performance bottlenecks on the main ClickHouse database due to table scans. Alternatively, using the same instance with a separate database would likely degrade insert performance due to materialized views.

In contrast, the Rust-based pipeline provides the necessary extensibility and control to support multiple data sources and efficient scaling, justifying the initial investment in complexity.

#### Data Integrity and Recovery

- **Idempotency**: All transformation and load operations are designed to be idempotent, allowing safe retries in case of failures.

- **Schema Evolution and Backfilling**: By keeping raw data separate from the transformed graph schema, we maintain flexibility to modify the graph structure without losing historical CDC data. If the graph schema changes, we can replay transformations from the raw data to backfill the entire graph from scratch.

- **Monitoring**: The indexer tracks metrics such as processing lag, batch sizes, error rates, and data freshness to ensure the graph database remains current and healthy.

The resulting graph-structured data in ClickHouse is what the Knowledge Graph queries at runtime.
