---
title: Service Ping Data Flows
description: "Documentation of service ping data flows across different deployment types using markdown-friendly diagrams"
---

## Overview

This document provides a comprehensive view of how Service Ping data flows across GitLab's different deployment types. Service Ping is GitLab's mechanism for collecting usage analytics and operational metrics from GitLab instances to help improve the product and provide insights to both GitLab and our customers.

The data flows vary significantly depending on the deployment type:

- **GitLab.com (SaaS)**: Our multi-tenant cloud offering with the highest volume of data
- **Self-Managed**: Customer-hosted GitLab instances with varying configurations
- **GitLab Dedicated**: Single-tenant cloud instances managed by GitLab

Each deployment type has unique characteristics in terms of data collection frequency, payload size, network topology, and privacy considerations. Understanding these differences is crucial for maintaining data quality, ensuring reliable collection, and troubleshooting issues across our analytics infrastructure.

### Service Ping Metric Types

Service Ping collects different types of metrics, each with distinct data flow patterns and collection mechanisms:

- **Database Metrics**: Aggregated counts and statistics from the GitLab database (users, projects, issues, etc.)
- **Redis Metrics**: Usage counters and feature adoption data stored in Redis
- **Prometheus Metrics**: Infrastructure and application performance metrics
- **License Metrics**: Subscription and feature usage data
- **Configuration Metrics**: Instance settings and feature flags
- **Custom Metrics**: Application-specific measurements and business logic calculations

The collection, aggregation, and transmission of these metric types can vary significantly based on the source system, data volume, and deployment constraints. Some metrics are collected in real-time, others are pre-aggregated, and some require special handling for privacy or performance reasons.

