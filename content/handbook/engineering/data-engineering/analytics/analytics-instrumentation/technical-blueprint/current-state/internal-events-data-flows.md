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
