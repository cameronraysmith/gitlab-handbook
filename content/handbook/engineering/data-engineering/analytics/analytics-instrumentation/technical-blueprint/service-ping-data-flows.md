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
- **Database Metrics**: Aggregated counts and statistics from the GitLab database
- **Redis Metrics**: Usage counters and feature adoption data stored in Redis
- **Prometheus Metrics**: Infrastructure and application performance metrics
- **License Metrics**: Subscription and feature usage data
- **Configuration Metrics**: Instance settings and feature flags
- **Custom Metrics**: Application-specific measurements and business logic calculations

### Service Ping Metric Types

Service Ping collects different types of metrics, each with distinct data flow patterns and collection mechanisms:

- **Database Metrics**: Aggregated counts and statistics from the GitLab database (users, projects, issues, etc.)
- **Redis Metrics**: Usage counters and feature adoption data stored in Redis
- **Prometheus Metrics**: Infrastructure and application performance metrics
- **License Metrics**: Subscription and feature usage data
- **Configuration Metrics**: Instance settings and feature flags
- **Custom Metrics**: Application-specific measurements and business logic calculations

