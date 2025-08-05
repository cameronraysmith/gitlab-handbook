---
title: 'Cells: Organization migration'
status: proposed
creation-date: "2024-05-01"
authors: [ "@dbalexandre", "@mkozono" ]
coach: [ "@ayufan" ]
dris: [ "@sranasinghe", "@luciezhao" ]
approvers: [ "@sranasinghe", "@luciezhao" ]
owning-stage: "~devops::systems"
participating-stages: ["~devops::data stores", "~devops::systems"]
toc_hide: true
---

## Summary

When we reach production and can operate organizations on new [cells](../cells), we need to be able to move [organizations](https://docs.gitlab.com/ee/user/organization/) from GitLab.com into a cell or between any two cells. The Organization Migration project provides tooling and processes to do so.

The first major target is to begin moving easy-to-move organizations from the legacy cell (legacy GitLab.com infrastructure) to "Protocells" in FY27Q1. We know that we cannot finish Organization Migration as a "complete feature" by then, therefore early iterations must use approaches which are more manual and more specific to this first use-case.

## Motivation

Organization Migration will allow organizations to be moved to our scalable cells architecture, future-proofing our GitLab.com services as GitLab grows. This way, we guarantee that we will be able to deliver a consistently excellent service for our GitLab.com customers with all the advantages that come with the cells architecture.

### Goals

- Move organizations off GitLab.com or between Cells to rebalance them with minimal downtime:
  - Maximum downtime requirements for moving an organization and cutting it over to the target cell are as follows:
    - FY27Q1 initial migrations to Protocells - For cohorts of inactive users, there is no hard requirement on maximum downtime. Cohorts can be small initially. We can use a dump and restore approach during organization downtime if needed.
    - FY27Q1-FY27Q2 - For cohorts with active users: 24 hours maximum. Consider selecting initial cohorts that have long periods of low activity.
    - FY27Q2 - Minimizing downtime will become a high priority
    - Long-term vision - Ideally 0. Low enough to not have to coordinate the migration with them.
  - Reuse Geo code to replicate non-PostgreSQL data continuously for a particular organization.
  - Implement a reliable and scalable tool to copy all PostgreSQL data for a particular organization from the source database and write it to the target database present in another cell.
  - Create the Organization Migration orchestrator tool that will:
    - Set up and manage the replication of non-PostgreSQL data for a particular organization.
    - Put an organization into a maintenance mode.
    - Start the PostgreSQL data copy.
    - Handle tables exempt from sharding.
    - Rebuild the ElasticSearch and Zoekt data.
    - Rebuild the ClickHouse data.
    - Monitor the replication process.
    - Perform the switchover.
    - Remove all organization data that has been moved over.
  - Implement robust error handling and monitoring to quickly identify and resolve any issues in the data synchronization process.
- Ensure there's no data loss or corruption during the move. The process must ensure that all data at the source cell is copied to the target cell.
- Ensure the process for moving data from one cell to another is timely and allows for reasonable throughput. Moving many organizations simultaneously shouldn't put undue strain on the infrastructure.
- Ensure there is no downtime while turning on/off the replication on live systems. Both GitLab.com and the target cell will have live organizations with users consuming services. Therefore, we cannot afford to incur downtime to configure the replication.

### Non-Goals

- The decision of which organization lives in which cell.
- Support for self-hosted installations.
- Geo may or may not be configured, or partially configured, on GitLab.com. This document does not require a decision at the time of writing.

## High-Level Proposal

A organization move can be broken down into five distinct high-level phases:

1. **Continuously replicate an organization's non-PostgreSQL data from the source cell to the target cell.**

    1. Organization Migration will reuse [Geo](https://docs.gitlab.com/ee/administration/geo/) code to transfer non-PostgreSQL data continuously to the target cell.

       The purpose is to reuse GitLab Geo code to replicate organization data outside the PostgreSQL database (files, Git data, object storage, container registry, etc.) from the source cell to the target cell. Given that cells cannot use PostgreSQL streaming replication, we need to make Geo independent of the method of PostgreSQL replication. This way, the target cell can connect directly to the source cell database or use PostgreSQL logical replication.

1. **Prepare the organization for the switchover.**

    1. Put the organization into a [maintenance mode](https://gitlab.com/groups/gitlab-org/-/epics/13800).

       A switchover requires a maintenance window in which updates to the source cell are blocked to ensure the switchover can occur without data loss. To block new writes to the data on the source Cell, we put the organization in maintenance mode. This means that the organization's users cannot make any writes to it while in maintenance mode.

       The maintenance window ends once the replication of all the organization's data is completely finished and verified and the routing table is updated. So, to keep the window as short as possible, we should ensure that non-PostgreSQL data replication and verification processes are as close to 100% as possible during active use, and that the newer changes are almost immediately replicated to the target cell before putting the organization in maintenance mode.

1. **Copy organization's PostgreSQL data from the source cell to the target cell.**

    1. Copy data for a particular organization from the source database and write it to the target database present in another cell.

       Copy data for a particular organization from the source database in multiple tables based on `organization_id` and write it to the database present in the target cell.

       Early Organization Migration will implement a tool that uses the [COPY approach](https://gitlab.com/gitlab-org/gitlab/-/issues/473894) to transfer PostgreSQL data during cutover. This requires a long downtime to move large organizations, but can be very quick for small organizations.

       The tool is also responsible for the secrets/tokens stored at rest (database). It will establish a trust between the source and target cell to either re-encrypt data inline or prepare the encrypted data on the source cell to be re-encrypted with a transport key and re-encrypted to the target cell after the process finishes. This document does not require a decision at the time of writing.

    1. Handle tables exempt from sharding.

       Some tables are missing the sharding key, so the tooling will need to know how to move the data in each of these tables to the target database. This must happen after the organization database data copy is complete.

    1. Handle the ElasticSearch and Zoekt data.

       TBD

    1. Rebuild the ClickHouse data.

       We don't have the `organization_id` available in ClickHouse to move the data to another cell, and most data in ClickHouse is built from PostgreSQL. So once the organization database data copy is complete, we must rebuild the ClickHouse data from PostgreSQL data.

       It is important to note that the Analytics Data Working Group is investigating different ways of syncing data, which would automatically pick up database-level changes and apply them to ClickHouse databases. Since the Organization Migration re-creates data on the target cell and drops data from the source cell, changes will be picked up by ClickHouse automatically, and the Organization Migration does not need to know about ClickHouse. This is still in [the research phase](https://gitlab.com/gitlab-org/architecture/gitlab-data-analytics/design-doc/-/blob/master/areas/synchronization.md?ref_type=heads#goals-and-objectives.).

1. **Switchover and update the routing information.**

    There are no new writes to the organization data in the source cell, and the
    organization database in the source cell is equal to the organization data in
    the target cell. So, we change the routing information for the organization
    `cell_id`. When we update the `cell_id`, it will automatically make the given
    cell authoritative to handle traffic for the given organization, and we can
    disable the maintenance mode.

1. **Remove all organization data that has been moved over.**

    1. Delete organization's stale data from the source cell:

        1. Remove all data from the PostgreSQL database.

        1. Remove all data from tables exempt from sharding.

        1. Rebuild the ClickHouse data.

        1. Remove all non-PostgreSQL data.

    1. Delete organization's stale data from the targer cell:

        1. Remove all data from the Geo tracking database.

## Implementation Roadmap

Based on the [Near-term vision for Protocells FY26Q3-FY27Q1](#near-term-vision-for-protocells-fy26q3-fy27q1), as of July 2025, the [Organization Migration](https://gitlab.com/groups/gitlab-com/gl-infra/-/epics/1626) implementation will proceed through several phases:

### **FY26 Q3: Protocells Foundation**

**Goal**: Establish the foundational capabilities to move the first cohorts of organizations from the Legacy Cell to Protocells.

- **Cohort Selection**: Define and select granular cohorts for initial migrations (e.g. first, organizations with no Git repos or object storage data, second, ...)
- **Add Geo Selective Sync by Organization**: This feature allows Geo to replicate all Git, container registry, and object storage data
- **Infrastructure Preparation**: Configure Protocells to act as Geo secondary sites of the Legacy Cell
- **Manual Migration Tooling**: Develop scripts and playbooks for orchestrating an organization data migration
- **PostgreSQL Data Copy**: Implement PostgreSQL data extraction and insertion for organization-scoped data

### **FY26 Q4: Test and Expand Migration Capabilities**

**Goal**: Begin testing migrations in staging and production infrastructure. Expand the cohorts that can be migrated by continuing to support more data types in selective sync by organization.

- **Continue Adding Geo Selective Sync by Organization**: This feature allows Geo to replicate all Git, container registry, and object storage data
- **Handle replication of cell-local tables**: Handle LFS objects rows, and references to shards table
- **Basic Validation**: Create checksumming and validation tools for PostgreSQL data
- **Quiesce data**: Prevent and block writes to an organization's data to ensure data integrity during cutover
- **Finalize migration**: Re-route requests to the destination cell, allow writes to the organization

### **FY27 Q1: Production Migration Execution**

**Goal**: Begin moving real organizations from the Legacy Cell to Protocells.

- **Initial Cohort Migrations**: Start with the smallest, simplest organizations (inactive users, minimal data)
- **React to High-Priority Needs**: Implement bug fixes and better observability

### **Beyond FY27 Q1: Scale and Optimize**

**Future Considerations** (timeline to be determined based on learnings from initial migrations):

- **Automated Orchestration**: Reduce manual intervention required for migrations
- **Larger Organization Support**: Improve migration experience of more complex organizations with more data
- **Reduced Downtime**: Minimize maintenance windows
- **Cross-Cell Rebalancing**: Enable moving organizations between any cells (not just from Legacy Cell)

### **Success Metrics**

In rough order or priority:

- Number of organizations successfully migrated from Legacy Cell
- Data integrity validation (zero data loss)
- Infrastructure stability during migrations
- Migration downtime per organization
- Operational toil reduction over time

## Long-term vision

### Overview of components involved in data replication

The automated data replication system uses a combination of PostgreSQL logical replication, message queuing, and background job processing to continuously sync organization data between cells. This diagram shows the key components and their interactions:

```mermaid
flowchart TD
  subgraph Source Cell
    PG1[PG]
    Gitaly1[Gitaly]
    GCS1[GCS]
    SiphonProducer[Siphon producer;<br>row filter by org]
    Puma[Puma]
    NATS[NATS]
  end

  subgraph Destination Cell
    PG2[PG]
    Gitaly2[Gitaly]
    GCS2[GCS]
    SiphonConsumer[Siphon<br>consumer]
    Sidekiq[Sidekiq]
  end

  %% Flow connections
  SiphonProducer -->|create and read publications| PG1
  SiphonProducer --> NATS
  NATS -->|PG data change events| SiphonConsumer
  SiphonConsumer -->|upsert and delete org data| PG2

  SiphonConsumer --> Sidekiq
  Sidekiq -->|mostly reads| PG2
  Sidekiq -->|ask to do fetch| Gitaly2
  Sidekiq -->|upload file| GCS2

  Puma --> PG1
  Puma --> Gitaly1
  Puma --> GCS1
  Puma -->|download file| Sidekiq
  Gitaly2 -->|git fetch| Puma
```

### Components involved in configuring a new organization migration

Before data replication can begin, several components must be configured and coordinated. An external orchestration system manages the setup process across both source and destination cells.

An application external to both cells, for example something like Switchboard, is responsible for:

- Configuring a NATS service
- Configuring Siphon producer(s) and consumer(s)
- Using GitLab Rails API to configure a new organization migration

```mermaid
flowchart TD
  Switchboard[Orchestration Application]

  subgraph Destination Cell
    DestAPI[GitLab Rails API]
    DestPG[PostgreSQL]
    SiphonConsumer[Siphon Consumer]
    DestTrackingPG[Geo Tracking PostgreSQL]
  end

  subgraph Source Cell
    SourceAPI[GitLab Rails API]
    SourcePG[PostgreSQL]
    SiphonProducer[Siphon Producer]
    NATS[NATS Service]
  end

  %% Switchboard initiates the process
  Switchboard -->|Configure| NATS
  Switchboard -->|Configure| SiphonProducer
  Switchboard -->|Configure| SiphonConsumer
  Switchboard -->|Create org move object| SourceAPI
  Switchboard -->|Create org move object| DestAPI
  Switchboard -->|Create DB| DestTrackingPG

  %% API interactions with databases
  SourceAPI -->|Save settings| SourcePG
  DestAPI -->|Save settings| DestPG

  %% Subcomponent setup
  SiphonProducer -->|Create publications| SourcePG
```

### Data replication flow example

This sequence diagram illustrates how the system handles a typical data change event, using a CI job artifact upload as an example. The flow demonstrates the end-to-end process from initial data creation to final replication and file synchronization.

```mermaid
sequenceDiagram
  participant Runner as Runner
  participant SourcePuma as Puma
  participant SourcePG as PostgreSQL
  participant SiphonProducer as Siphon Producer
  participant NATSService as NATS
  participant SiphonConsumer as Siphon Consumer
  participant DestPG as PostgreSQL
  participant DestSidekiq as Sidekiq
  participant DestS3 as S3

  Note over SourcePuma,NATSService: Source Cell
  Runner->>SourcePuma: Upload artifact
  SourcePuma->>SourcePG: Insert `ci_job_artifacts` row
  SourcePuma->>SourcePG: Insert `org_1_events` row

  Note over SiphonProducer,SiphonConsumer: PostgreSQL Replication Layer
  SiphonProducer->>SourcePG: Read from LR publication
  SiphonProducer->>SiphonProducer: Filter by organization_id
  SiphonProducer->>NATSService: Publish insert artifact event

  Note over SiphonConsumer,DestSidekiq: Destination Cell - Replication Processing
  NATSService->>SiphonConsumer: Deliver insert artifact event
  SiphonConsumer->>DestPG: Upsert `ci_job_artifacts` row
  SiphonConsumer->>DestPG: Insert `org_1_events` row
  DestSidekiq->>DestPG: Process `org_1_events` row
  DestSidekiq->>DestSidekiq: Enqueue artifact sync job

  Note over SourcePuma,DestS3: File Replication
  DestSidekiq->>DestPG: Insert to `job_artifact_registry` in Tracking DB
  DestSidekiq->>DestPG: Query artifact metadata
  DestSidekiq->>SourcePuma: GET /api/v4/internal/geo/retrieve/job_artifact/{id}
  SourcePuma->>DestSidekiq: Return artifact file
  DestSidekiq->>DestS3: Upload file
  DestSidekiq->>DestPG: Update registry status to "synced"
```

## Near-term vision for Protocells FY26Q3-FY27Q1

The following sections describe many possible paths to performing organization data migration, each with different trade-offs in terms of complexity, downtime, and operational requirements.

The current direction is the [Geo-leveraged migration process](#geo-leveraged-migration-process).

### Geo-leveraged migration process

This approach repurposes existing Geo replication infrastructure to handle organization migration. By configuring the destination cell as a temporary Geo secondary site, we can leverage proven replication mechanisms while minimizing custom development.

Unfortunately we must disable Geo configuration in Protocells. Then we can more easily configure the Protocell to act as a secondary Geo site without designing cascading replication or resolving Geo/Organization Migration conflicts. But this tradeoff is acceptable because legacy GitLab.com does not have Geo as a disaster recovery option.

This approach is aligned with the [Long-term vision](#long-term-vision), unlike the [Fully manual migration process](#fully-manual-migration-process). Therefore if it can be achieved in time, it is more efficient overall.

```mermaid
sequenceDiagram
  actor SRE as SRE/Ansible playbook(s)
  participant LDeploy as Legacy Deployment Tooling
  participant TS as Topology Service
  participant LPG as Legacy PG DB
  participant LRails as Legacy Rails
  participant PDeploy as Protocell Deployment Tooling
  participant PPG as Protocell PG DB
  participant PRails as Protocell Rails
  Note right of SRE: A process leveraging Geo mostly as-is

  Note right of SRE: Pre-move replication of non-PG data

  Note right of SRE: Copy PG data

  SRE ->> LPG: Select data for org 2
  LPG ->> SRE: Return data
  SRE ->> PPG: Insert data for org 2
  SRE ->> PPG: If session_replication_role is used, check all foreign keys for org 2

  Note right of SRE: Configure Geo
  SRE ->> PRails: Insert to `geo_nodes` with the Protocell's `geo_node_name`
  SRE ->> PRails: Choose selective sync by org
  SRE ->> PRails: Confirm Geo replication is working

  Note right of SRE: Pre-move checks
  SRE ->> SRE: Both cells same version

  Note right of SRE: Quiesce org 2 data
  SRE ->> LDeploy: Block post-deployment migrations
  SRE ->> PDeploy: Block post-deployment migrations
  SRE ->> LDeploy: Block upgrades
  SRE ->> PDeploy: Block upgrades
  SRE ->> LRails: Archive root group
  SRE ->> TS: Add maintenance page for org 2 (block non-group user actions)
  SRE ->> SRE: Drain org 2 requests/jobs if possible to observe. Else wait X minutes
  SRE ->> LPG: Capture unstarted and in-progress background migrations

  Note right of SRE: Copy PG data again

  SRE ->> LPG: Select data for org 2
  LPG ->> SRE: Return data
  SRE ->> PPG: Identify data that was deleted on Legacy
  SRE ->> PRails: Delete data that was deleted on Legacy (including non-PG data)
  SRE ->> PPG: Insert data for org 2
  SRE ->> PPG: If session_replication_role is used, check all foreign keys for org 2

  Note right of SRE: Finalize copying non-PG data
  SRE ->> PRails: Wait until Geo replication and verification is 100%

  Note right of SRE: Validate PG data
  SRE ->> LPG: Get list of filtered table checksums
  SRE ->> PPG: Get list of filtered table checksums

  Note right of SRE: Go no-go decision

  SRE ->> TS: Route org 2 to Protocell
  SRE ->> TS: Remove maintenance page for org 2
  SRE ->> PRails: Unarchive root group

  Note right of SRE: Post move hooks

  SRE ->> LRails: Re-run background migrations that are in-progress on legacy cell
```

### Fully manual migration process

This approach provides maximum control, and there are more options for cutting scope if time runs out. If we cannot find the capacity for the [Geo-leveraged migration process](#geo-leveraged-migration-process), then it may be necessary to go with a much more manual approach.

However, this approach may contain more unknown unknowns.

```mermaid
sequenceDiagram
  actor SRE as SRE/Ansible playbook(s)
  participant TS as Topology Service
  participant LPG as Legacy PG DB
  participant LRails as Legacy Rails
  participant LGCS as Legacy GCS
  participant PPG as Protocell PG DB
  participant PRails as Protocell Rails
  participant PSidekiq as Protocell Sidekiq
  participant PGitaly as Protocell Gitaly
  participant PS3 as Protocell S3
  Note right of SRE: A fully manual process

  SRE ->> LRails: Archive root group
  SRE ->> TS: Add maintenance page for org 2
  SRE ->> SRE: Drain org 2 requests/jobs if possible to observe. Else wait X minutes

  Note right of SRE: Copy PG data
  SRE ->> LPG: Select data for org 2
  LPG ->> SRE: Return data
  SRE ->> PPG: Select existing data for org 2
  SRE ->> PPG: Delete org 2 data that should not exist
  SRE ->> PPG: Insert data for org 2
  SRE ->> PPG: If session_replication_role is used, check all foreign keys for org 2

  Note right of SRE: Copy Git data
  SRE ->> LRails: Query Git repository paths for org 2
  loop For each repository
    SRE ->> PGitaly: rsync --checksum --archive (bonus, we can dry run this)
    SRE ->> PPG: Assign shard
    SRE ->> PGitaly: Will the repo just work?
  end

  Note right of SRE: Copy object storage data<br>except container registry data
  loop For each data type
    SRE ->> PRails: List file paths for org 2
    LGCS ->> SRE: Stream listed files in parallel
    SRE ->> PS3: Stream listed files in parallel
  end

  Note right of SRE: Copy container registry data
  loop For each container repository in org 2
    SRE ->> LRails: List tag + digest tuples for the container registry
    loop For each tag + digest tuple
      SRE ->> LRegistry: docker pull
      SRE ->> PRegistry: docker push
    end
  end

  Note right of SRE: Validate PG data
  SRE ->> LPG: Get list of filtered table checksums
  SRE ->> PPG: Get list of filtered table checksums
  Note right of SRE: Validate Git data
  SRE ->> LRails: Get list of repo checksums for org 2
  SRE ->> PRails: Get list of repo checksums for org 2
  Note right of SRE: Validate object storage data
  SRE ->> LRails: Get list of base64 encoded CRC32C checksums for each file for org 2
  SRE ->> PRails: Get list of base64 encoded CRC32C checksums for each file for org 2

  Note right of SRE: Go no-go decision

  SRE ->> TS: Route org 2 to Protocell
  SRE ->> TS: Remove maintenance page for org 2

  Note right of SRE: Post move hooks

  SRE ->> LRails: Re-run background migrations that are in-progress on legacy cell
```

#### Manual options for copying Git data

The following options provide different approaches to copying Git repositories, each with specific advantages and operational considerations.

##### Option 1: Rsync

Direct file-level synchronization using rsync provides the fastest transfer method and allows for dry-run validation. Since an organization's Git repositories are mixed with other organizations', we may need to use an rsync command per repository. To minimize downtime, we must sync while an organization is active, and propagate deletions.

```mermaid
sequenceDiagram
  actor SRE as SRE/Ansible playbook(s)
  participant LPG as Legacy PG DB
  participant LRails as Legacy Rails
  participant PRails as Protocell Rails
  participant PGitaly as Protocell Gitaly
  participant PPG as Protocell PG DB

  Note right of SRE: Copy Git data option 1 - rsync
  SRE ->> LRails: Query Git repository paths for org 2
  loop For each repository
    SRE ->> PGitaly: rsync --checksum --archive (bonus, we can dry run this)
    SRE ->> PPG: Assign shard in accordance with rsync destination
  end
```

##### Option 2: Backup/restore

Using built-in backup and restore functionality ensures compatibility and handles repository metadata correctly. This approach is slow but provides the highest confidence in data integrity. Minimizing organization downtime is difficult.

```mermaid
sequenceDiagram
  actor SRE as SRE/Ansible playbook(s)
  participant LRails as Legacy Rails
  participant PRails as Protocell Rails
  participant PPG as Protocell PG DB

  Note right of SRE: Copy Git data option 2 - Backup/restore
  SRE ->> LRails: Create selective backup of org 2 repositories
  SRE ->> SRE: Transfer backup files to Protocell
  SRE ->> PPG: Assign shards
  SRE ->> PRails: Restore repositories from backup
```

##### Option 3: Minimal adaptation of Geo code

This approach reuses existing Geo synchronization logic with minimal modifications, providing a balance between development effort and operational reliability.

```mermaid
sequenceDiagram
  actor SRE as SRE/Ansible playbook(s)
  participant LRails as Legacy Rails
  participant PRails as Protocell Rails
  participant PSidekiq as Protocell Sidekiq
  participant PPG as Protocell PG DB
  participant PGitaly as Protocell Gitaly

  Note right of SRE: Copy Git data option 3 - Minimal<br>adaptation of Geo code
  SRE ->> PPG: List org 2 Git repos
  SRE ->> LRails: Generate long-lived JWT token to authenticate Git requests
  SRE ->> PRails: Bulk enqueue repo sync jobs in org migration queue
  SRE ->> PSidekiq: Add a Sidekiq process listening to org migration queue
  loop Each repo sync job
    PSidekiq ->> PPG: Assign shard
    PSidekiq ->> PGitaly: Clone as mirror using JWT for auth
  end
```

##### Option 4: Legacy cell temporarily uses protocell's Gitaly storage

This approach minimizes data transfer by moving repositories directly to the destination cell's storage while they're still being served by the source cell. It requires careful coordination but can significantly reduce migration time.

```mermaid
sequenceDiagram
  actor SRE as SRE/Ansible playbook(s)
  participant LPG as Legacy PG DB
  participant LRails as Legacy Rails
  participant PPG as Protocell PG DB
  participant PGitaly as Protocell Gitaly

  Note right of SRE: Copy Git data option 4 - Legacy<br>temporarily uses protocell Gitaly
  SRE ->> LRails: Configure Protocell Gitalies as additional storage shards
  SRE ->> LRails: Query all projects for org 2
  loop For each project
    SRE ->> LRails: Backup repo so we can restore all org 2 repos if needed
    SRE ->> LRails: POST /projects/{id}/repository_storage_moves
    LRails ->> PGitaly: Repos transfer in background
    SRE ->> LRails: Monitor move status until "finished"
  end
  SRE ->> PPG: Assign shards (in accordance with the above moves)
```

#### Manual options for copying container registry data

Container registry data presents unique challenges due to its distributed nature and blob deduplication. Unlike other data types, container registry blobs are shared across the entire registry and cannot be easily scoped to individual organizations.

How can we identify a specific organization's container registry data? We can query the PostgreSQL database for "container repositories" which are associated with projects.

How can we copy the associated object storage files? Unfortunately the file structure is not entirely scoped by namespace or project. Blobs are deduplicated by digest for the whole registry.

So we probably need to talk to the registry service either directly or through methods in the GitLab Rails application.

##### Option 1: Script doing pull and push

This approach uses standard Docker registry protocols to transfer container images. It's the most straightforward method but can be slow for large registries with many layers.

The inner loop is roughly what the Geo container repository sync job does under the hood.

```mermaid
sequenceDiagram
  actor SRE as SRE/Ansible playbook(s)
  participant LRails as Legacy Rails
  participant LRegistry as Legacy Registry
  participant PRegistry as Protocell Registry

  Note right of SRE: Copy container registry data
  loop For each container repository in org 2
    SRE ->> LRails: List tag + digest tuples for the container registry
    loop For each tag + digest tuple
      SRE ->> LRegistry: docker pull
      SRE ->> PRegistry: docker push
    end
  end
```

##### Option 2: Use Container Registry API + Blob Mapping

This approach directly manipulates the underlying storage blobs, potentially offering better performance by avoiding the Docker protocol overhead. However, it requires deep knowledge of the registry's internal structure.

```mermaid
sequenceDiagram
  actor SRE as SRE/Ansible playbook(s)
  participant PRails as Protocell Rails
  participant LGCS as Legacy GCS
  participant PS3 as Protocell S3
  participant PPG as Protocell PG DB

  Note right of SRE: Copy container registry data
  SRE ->> PRails: List container repositories for org 2
  loop For each container repository
    SRE ->> PRails: List all tags and manifests
    SRE ->> PRails: Get blob digests for each manifest
    SRE ->> LGCS: Copy specific blobs by SHA256 digest
    SRE ->> PS3: Write blobs to target registry bucket
  end
  SRE ->> PPG: Update container repository metadata
```

## Migration approaches at different major iterations of Cells

**This section is out-of-date, as are the phase names Cells 1.0, 1.5, and 2.0.** But this content may still be useful as a point of reference.

As we build out Cells, we need a way to test the functionality at each [major iteration](_index.md#cells-iterations). We want to dog food the new Cells deployment together with Organizations. The first iteration of Cells will have limited functionality, therefore, we cannot move all GitLab top-level groups out of the Legacy Cell to another Cell without severely impacting productivity. The following section outlines our approach to moving select top-level groups off the Legacy Cell into another Cell for dog food purposes, and how we reconcile the top-level group as the Cells development progresses through the iterations.

We will need to adopt different approaches for each major iteration of the Cells evolution based on which technologies are available at each iteration.

As we discuss creating and migrating Organizations, it's important to call out that top-level groups will retain their URL as they move between Organizations. For example, when a customer's top-level group is moved from the [default Organization](../organization/_index.md#glossary) to their own Organization, their method of access remains unchanged. This means bookmarks, Git remote URLs, etc., for projects in these top-level groups remain unchanged and require no action from users or updates to automation after a migration.

### Cells 1.0

Cells 1.0 will use [Direct Transfer (DT)](https://docs.gitlab.com/ee/user/group/import/) to move internal top-level groups to a separate Organization.

We still need to evaluate and address any gaps, but this is the only option available in this time frame.

DT is a `copy` instead of a `move` operation.
This means that DT will generate new IDs when the data is imported into a new Organization.
It does not make sense to evolve DT to work as a `move` operation, because its core purpose is to import and export data.

It makes sense for DT to evolve to work with Organizations in time for Cells 1.0. This is not a throwaway effort, because DT will need to be supported when we have Cells and Organizations.

Limitations:

- Only top-level groups can be moved between organizations.
- New IDs will be generated which will break automation and integrations - This is acceptable since we will only be moving a limited set of internal top-level groups.
- Public top-level groups cannot be hosted on other Cells, only on the Legacy Cell.
- Several [features available on GitLab.com are not supported on Cells](iterations/cells-1.0.md#features-on-gitlabcom-that-are-not-supported-on-cells) at this iteration.

We will migrate a few small GitLab internal top-level groups to Organizations on another Cell using direct transfer. There will be migrations of Organizations between Cells for Cells 1.0. The specific top-level groups to be migrated will be identified in due course.

![gitlab-org-migrations-cells-1-0](/images/design-documents/cells/gitlab_org_migrations_cells_1_0.drawio.png)

All existing top-level groups on GitLab.com are part of the `default Organization`.
A list of all GitLab top-level groups can be found [in this Google doc (internal link)](https://docs.google.com/spreadsheets/d/18JSGNWYXhAofSqPPLCh_wb0dc9wTT9HuOucHegmsYhA/edit#gid=0).

We will create a new temporary Organization (GitLab Inc.) in a Cell (not Legacy Cell).

We will use [direct transfer](https://docs.gitlab.com/ee/user/group/import/)
or [congregate](https://gitlab.com/gitlab-org/professional-services-automation/tools/migration/congregate) to migrate select top-level groups belonging to GitLab Inc. from the `default Organization` in the Legacy Cell to the GitLab Inc. Organization on the other Cell. If [Org mover](https://gitlab.com/groups/gitlab-org/-/epics/12859) is ready in time, we will use it instead.

All traffic to the top-level groups being migrated will be blocked for the duration of the migration. After the migration is complete, traffic will be resumed and redirected to the other Cell where the groups are located. They will be read/write and fully operational.

### Cells 1.5

At this Cells iteration the focus will be moving top-level groups into Organizations and then migrating those Organizations from the Legacy Cell to other Cells.

We will establish a process for moving top-level groups between Organizations on the same Cell. This functionality is net new and will need to be developed in time for Cells 1.5. It is also a pre-requisite for Org mover to move an Organization between Cells. The work is tracked by [epic 11711](https://gitlab.com/groups/gitlab-org/-/epics/11711).

The solution will need to re-write the org IDs when a top-level group is moved to a new Organization.
A [new solution](https://gitlab.com/groups/gitlab-org/-/epics/11711) is preferable to using the existing DT, because DT is more complex than re-writing IDs.
The new solution would also ensure that new IDs are only generated where necessary when a top-level group is moved into a new Organization.
This improves the experience for users, as it minimizes the changes users have to make to their local repositories, bookmarks, etc. to match the new IDs and paths.

After the top-level groups for a customer are in their own Organization on [Legacy Cell)](goals.md#legacy-cell), the Organization will be put into [maintenance mode](https://gitlab.com/groups/gitlab-org/-/epics/13800) to prevent further changes to the Organization's data while it's being migrated. Org mover then moves the entire Organization from the Legacy Cell to another Cell. After the Org is on the other Cell, traffic routing for the Organization is switched to the other Cell and maintenance mode for the Organization is disabled. The new Organization will not be fully operational on the Other Cell.

Limitations:

- Only top-level groups can be moved between Organizations.
- It will only be possible to move top-level groups between organizations in the same Cell - This is acceptable because our primary use case involves creating a new Organization for a customer in Cell 1 and moving their top-level groups into this Organization. Groups will not need to be moved across Cells at this iteration.
- Public top-level groups cannot be hosted on other Cells, only on the Legacy Cell.

Note, GitLab top-level groups cannot be consolidated under a single GitLab Organization on the Cell hosting the GitLab Inc Organization at this point because many GitLab top-level groups are public groups. Public groups are only supported on the Legacy GitLab Cell. This will need to wait until the Cells-2.0 iteration.

### Cells 2.0

At this iteration it is anticipated that we will have a fleet of Cells. Load across these Cells will need to be rebalanced as Organizations grow requiring a mechanism for moving Organizations between Cells. Org mover will be evolved to move Organizations between Cells.

There is also a need to move top-level groups between Organizations that are on different Cells. The primary use case is to support mergers between two customer Organizations. We do not currently have solution for this. We will in due course evaluate whether org mover should be evolved to move top-level groups between Cells and other approaches.

Limitations:

- Only top-level groups can be moved between organizations.

At Cells 2.0, we will consolidate all GitLab top-level groups under the GitLab Organization by merging the top-levels groups that are part of the GitLab Inc Organization with the main GitLab Organization - the long term home for all GitLab top-level groups.

![gitlab-org-migrations-cells-2-0](/images/design-documents/cells/gitlab_org_migrations_cells_2_0.drawio.png)

All remaining top-level groups belonging to GitLab on the Legacy Cell will be moved to the GitLab Organization. The entire GitLab Organization will be moved to the Cell hosting the GitLab Inc Organization using org mover. Following this, the two Organizations (GitLab and GitLab Inc) will be consolidated by moving the top-level groups in the temporary GitLab Inc Organization into the GitLab Organization. The GitLab Inc org will then be deleted.
