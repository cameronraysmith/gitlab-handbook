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

## Self-Managed Instance Data Flow

The following sequence diagram shows how Service Ping data flows from feature usage to the data warehouse for self-managed GitLab instances:

<svg width="900" height="600" xmlns="http://www.w3.org/2000/svg">
  <!-- Title -->
  <text x="450" y="25" text-anchor="middle" font-family="Arial, sans-serif" font-size="16" font-weight="bold">Service Ping Data Flow - Self-Managed Instances</text>
  
  <!-- Actors -->
  <g id="actors">
    <!-- Feature Teams -->
    <rect x="50" y="50" width="100" height="40" fill="#e1f5fe" stroke="#0277bd" stroke-width="2"/>
    <text x="100" y="75" text-anchor="middle" font-family="Arial, sans-serif" font-size="12" font-weight="bold">Feature Teams</text>
    
    <!-- GitLab Monorepo -->
    <rect x="200" y="50" width="100" height="40" fill="#f3e5f5" stroke="#7b1fa2" stroke-width="2"/>
    <text x="250" y="75" text-anchor="middle" font-family="Arial, sans-serif" font-size="12" font-weight="bold">GitLab Monorepo</text>
    
    <!-- Redis -->
    <rect x="350" y="50" width="80" height="40" fill="#ffebee" stroke="#c62828" stroke-width="2"/>
    <text x="390" y="75" text-anchor="middle" font-family="Arial, sans-serif" font-size="12" font-weight="bold">Redis</text>
    
    <!-- PostgreSQL -->
    <rect x="480" y="50" width="80" height="40" fill="#e8f5e8" stroke="#2e7d32" stroke-width="2"/>
    <text x="520" y="75" text-anchor="middle" font-family="Arial, sans-serif" font-size="12" font-weight="bold">PostgreSQL</text>
    
    <!-- Service Ping Process -->
    <rect x="610" y="50" width="100" height="40" fill="#fff3e0" stroke="#ef6c00" stroke-width="2"/>
    <text x="660" y="75" text-anchor="middle" font-family="Arial, sans-serif" font-size="12" font-weight="bold">Service Ping</text>
    
    <!-- Version App -->
    <rect x="760" y="50" width="80" height="40" fill="#fce4ec" stroke="#ad1457" stroke-width="2"/>
    <text x="800" y="75" text-anchor="middle" font-family="Arial, sans-serif" font-size="12" font-weight="bold">Version App</text>
  </g>
  
  <!-- Lifelines -->
  <g id="lifelines" stroke="#666" stroke-dasharray="5,5">
    <line x1="100" y1="90" x2="100" y2="550"/>
    <line x1="250" y1="90" x2="250" y2="550"/>
    <line x1="390" y1="90" x2="390" y2="550"/>
    <line x1="520" y1="90" x2="520" y2="550"/>
    <line x1="660" y1="90" x2="660" y2="550"/>
    <line x1="800" y1="90" x2="800" y2="550"/>
  </g>
  
  <!-- Messages -->
  <g id="messages" font-family="Arial, sans-serif" font-size="11">
    <!-- 1. Feature implementation -->
    <line x1="100" y1="120" x2="250" y2="120" stroke="#333" stroke-width="2" marker-end="url(#arrowhead)"/>
    <text x="175" y="115" text-anchor="middle" fill="#333">Implement features</text>
    
    <!-- 2. Track events -->
    <line x1="250" y1="150" x2="390" y2="150" stroke="#333" stroke-width="2" marker-end="url(#arrowhead)"/>
    <text x="320" y="145" text-anchor="middle" fill="#333">track_event() calls</text>
    <text x="320" y="165" text-anchor="middle" fill="#666" font-size="10">increment metrics</text>
    
    <!-- 3. Store transactional data -->
    <line x1="250" y1="190" x2="520" y2="190" stroke="#333" stroke-width="2" marker-end="url(#arrowhead)"/>
    <text x="385" y="185" text-anchor="middle" fill="#333">Store transactional data</text>
    
    <!-- 4. Periodic collection - Redis -->
    <line x1="660" y1="250" x2="390" y2="250" stroke="#0066cc" stroke-width="2" marker-end="url(#arrowhead)"/>
    <text x="525" y="245" text-anchor="middle" fill="#0066cc">Fetch metrics</text>
    <text x="525" y="265" text-anchor="middle" fill="#666" font-size="10">(weekly)</text>
    
    <!-- 5. Periodic collection - PostgreSQL -->
    <line x1="660" y1="290" x2="520" y2="290" stroke="#0066cc" stroke-width="2" marker-end="url(#arrowhead)"/>
    <text x="590" y="285" text-anchor="middle" fill="#0066cc">Fetch aggregated data</text>
    
    <!-- 6. Construct payload -->
    <rect x="610" y="320" width="100" height="30" fill="#fff3e0" stroke="#ef6c00" stroke-width="1"/>
    <text x="660" y="340" text-anchor="middle" fill="#333">Construct JSON</text>
    <text x="660" y="355" text-anchor="middle" fill="#333">payload</text>
    
    <!-- 7. Send to Version App -->
    <line x1="660" y1="380" x2="800" y2="380" stroke="#0066cc" stroke-width="2" marker-end="url(#arrowhead)"/>
    <text x="730" y="375" text-anchor="middle" fill="#0066cc">POST Service Ping</text>
    <text x="730" y="395" text-anchor="middle" fill="#666" font-size="10">JSON payload</text>
    
    <!-- 8. Store in database -->
    <rect x="750" y="420" width="100" height="30" fill="#fce4ec" stroke="#ad1457" stroke-width="1"/>
    <text x="800" y="440" text-anchor="middle" fill="#333">Store in database</text>
  </g>
  
  <!-- Additional flow for data export -->
  <g id="export-flow">
    <!-- GCS Bucket -->
    <rect x="50" y="480" width="120" height="40" fill="#e3f2fd" stroke="#1976d2" stroke-width="2"/>
    <text x="110" y="505" text-anchor="middle" font-family="Arial, sans-serif" font-size="12" font-weight="bold">Google Cloud</text>
    <text x="110" y="520" text-anchor="middle" font-family="Arial, sans-serif" font-size="12" font-weight="bold">Storage</text>
    
    <!-- Snowflake -->
    <rect x="220" y="480" width="100" height="40" fill="#f1f8e9" stroke="#558b2f" stroke-width="2"/>
    <text x="270" y="505" text-anchor="middle" font-family="Arial, sans-serif" font-size="12" font-weight="bold">Snowflake</text>
    
    <!-- Lifelines for export -->
    <line x1="110" y1="520" x2="110" y2="570" stroke="#666" stroke-dasharray="5,5"/>
    <line x1="270" y1="520" x2="270" y2="570" stroke="#666" stroke-dasharray="5,5"/>
    
    <!-- Export to GCS -->
    <line x1="800" y1="470" x2="110" y2="470" stroke="#ff6600" stroke-width="2" marker-end="url(#arrowhead)"/>
    <text x="455" y="465" text-anchor="middle" fill="#ff6600" font-size="11">Scheduled pipeline export</text>
    
    <!-- Ingest to Snowflake -->
    <line x1="110" y1="540" x2="270" y2="540" stroke="#ff6600" stroke-width="2" marker-end="url(#arrowhead)"/>
    <text x="190" y="535" text-anchor="middle" fill="#ff6600" font-size="11">Data ingestion</text>
  </g>
  
  <!-- Arrow marker definition -->
  <defs>
    <marker id="arrowhead" markerWidth="10" markerHeight="7" refX="9" refY="3.5" orient="auto">
      <polygon points="0 0, 10 3.5, 0 7" fill="#333"/>
    </marker>
  </defs>
  
  <!-- Legend -->
  <g id="legend">
    <rect x="20" y="580" width="860" height="15" fill="#f5f5f5" stroke="#ccc"/>
    <text x="30" y="590" font-family="Arial, sans-serif" font-size="10" fill="#666">Data Flow: Feature usage → Redis/PostgreSQL → Service Ping process → Version App → Google Cloud Storage → Snowflake</text>
  </g>
</svg>

