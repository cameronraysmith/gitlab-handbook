---
title: "Product Security Requirements"
description: "ProdSecEng-specific guidance for evaluating and building solutions for Product Security team needs"
---

This page covers ProdSecEng-specific guidance for handling Product Security team requirements. For the full cross-team process covering intake, maintenance, co-creation, and sunsetting, see the [ProdSec to Product Workflow](/handbook/security/product-security/security-platforms-architecture/security-interlock/prodsec-to-product-workflow/).

## Pilot and Integration Engineering

ProdSecEng distinguishes two engineering focus areas when building solutions for Product Security teams:

**Pilot Engineering** delivers the desired outcome quickly, with modest regard to typical GitLab Engineering standards around design, UX, production readiness, and API compatibility. This does not mean low quality — documentation, automated testing, and minimizing tech debt are still expected. Existing custom tools used by the Security division are examples of Pilot Engineering work.

**Integration Engineering** takes Pilot Engineering work and contributes it to GitLab itself. ProdSecEng maintains these contributions until a formal handover to a GitLab Product team occurs. 

The full tooling inventory, including path-forward categories, is maintained in the [internal handbook](https://internal.gitlab.com/handbook/security/product_security/product_security_engineering/) (accessible to GitLab team members only). See the [tooling integration process](/handbook/security/product-security/security-platforms-architecture/product-security-engineering/detailed-workflow/#tooling-integration) for execution details.

## Build vs. Wait vs. Buy

When evaluating how to address a Product Security requirement, there are three possible actions. Hybrid approaches are possible — ProdSecEng may work in parallel with an in-flight project.

| Action | Description |
| --- | --- |
| **Build** | ProdSecEng plans and builds the solution |
| **Wait** | A GitLab development team has planned or in-flight work that will address the need |
| **Buy** | A third-party solution is procured |

### Considerations

**Build** gives us more control and enables dogfooding, but has opportunity costs and may diverge from the product team's vision.

**Wait** frees ProdSecEng capacity and promotes cross-team collaboration through feedback and early adoption, but timelines may slip or priorities may change.

**Buy** may be more robust or faster to procure, but creates vendor dependency, recurring costs, and doesn't contribute to the product or enable dogfooding.

## Team Responsibilities

| Team | Responsibility |
| --- | --- |
| Product Security teams | Submit requirements via [intake](/handbook/security/product-security/security-platforms-architecture/security-interlock/prodsec-to-product-workflow/#intake-workflow), participate in refinement and validation, provide feedback |
| ProdSecEng | Refine requirements, facilitate build/wait/buy decisions, implement and maintain solutions until handover |
| GitLab Product and Engineering Managers | Participate in [co-create](/handbook/security/product-security/security-platforms-architecture/security-interlock/prodsec-to-product-workflow/#co-create-workflow) and transition discussions, own features after handover |
