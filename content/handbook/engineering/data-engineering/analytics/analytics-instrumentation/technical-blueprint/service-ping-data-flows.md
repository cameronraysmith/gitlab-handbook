---
title: Service Ping Data Flows
description: "Documentation of service ping data flows across different deployment types using markdown-friendly diagrams"
---

## Overview

This document shows how Service Ping data flows across GitLab's different deployment types and metric sources. Service Ping is GitLab's mechanism for collecting usage analytics and operational metrics from GitLab instances.

The data flows vary across two key dimensions:

**Deployment Types:**

- **GitLab.com (SaaS)**: Multi-tenant cloud offering
- **Self-Managed**: Customer-hosted GitLab instances
- **GitLab Dedicated**: Single-tenant cloud instances managed by GitLab

**Metric Source Types:**

- **Database**: Aggregated counts and statistics from the GitLab database
- **Redis HLL**: HyperLogLog counters stored in Redis for unique count tracking
- **System**: System-level metrics and configuration data
- **Internal Events**: Event-based tracking and analytics
- **Redis**: General Redis-based counters and metrics
- **License**: Subscription and licensing information
- **Prometheus**: Infrastructure and application performance metrics

## Self-Managed Instance Data Flow

The following sequence diagram shows how Service Ping data flows from feature usage to the data warehouse for self-managed GitLab instances:

![Self-Managed Service Ping Flow](diagrams/self-managed-service-ping-flow.svg)

