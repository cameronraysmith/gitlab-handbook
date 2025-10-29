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

