---
title: "ProdSec to Product Process"
description: "Overview of ProdSecEng's interconnected workflows for turning internal tooling/automation needs into new product features"
---

## Overview

Product Security Engineering (ProdSecEng) serves as the steward of automation and tooling within Product Security (ProdSec), with the mission of shepherding internal tools into the GitLab product. 

This page describes the four interconnected workflows that enable ProdSecEng to effectively manage this lifecycle of security tooling and automation.

These workflows support the [Security Interlock](/handbook/security/product-security/security-platforms-architecture/security-interlock/) initiative: when Security teams build their own tooling to address gaps in GitLab's product, and there is a clear fit for other customers like us, ProdSecEng shepherds those internal tools into product features. This enables the Security division to dogfood our own product and allows GitLab to better serve the security teams of our customers.

Teams are always welcome to contribute directly to the product themselves instead of engaging with ProdSecEng. However if teams need support, then ProdSecEng offers a proven framework and dedicated capacity to help when needed.

## The Four Workflows

ProdSecEng operates four complementary workflows that work together to manage the full lifecycle of security tooling and automation:

| # | Workflow | Purpose | Status |
|---|----------|---------|--------|
| <span style="background-color:#e1f5ff; color:#1F1E24; padding:4px 8px; border-radius:3px; display:inline-block; width:100%;">1</span> | **[Intake](#intake-workflow)** | How ProdSecEng receives, evaluates, and accepts tooling/automation work | 🚧 In development  |
| <span style="background-color:#e8f5e9; color:#1F1E24; padding:4px 8px; border-radius:3px; display:inline-block; width:100%;">2</span> | **[Maintenance & Inventory Prioritisation](#maintenance-and-inventory-prioritisation-workflow)** | Ongoing maintenance of existing tooling until product integration or sunsetting | 🚧 In development  |
| <span style="background-color:#fff4e1; color:#1F1E24; padding:4px 8px; border-radius:3px; display:inline-block; width:100%;">3</span> | **[Co-create](#co-create-workflow)** | Collaborating directly with Product and Engineering; Product validation → Product integration | 🚧 In development |
| <span style="background-color:#fce4ec; color:#1F1E24; padding:4px 8px; border-radius:3px; display:inline-block; width:100%;">4</span> | **[Transition & Sunset](#transition-and-sunset-workflow)** | Migrate internal users to product feature and decommission internal tools | 🚧 In development |

### How the Workflows Connect

```mermaid
graph LR
    A[ProdSec builds their own tool] --> C{Decision: Self-service, or Engage with ProdSecEng?}
    B[ProdSec has a tooling need] --> C
    C --> D[Self-service]
    C --> |Engage ProdSecEng| E[Intake Workflow]
    E --> F[ProdSecEng take ownership]
    F --> G{Decision:Move to product, Maintain, Sunset?}
    G -->|Move to product| H[Co-create Workflow]
    G -->|Maintain| I[Maintenance Workflow]
    G -->|Sunset| J[Sunset/Transition Workflow]
    H --> K[Tool integrated into product, sunset internal tool]
    K --> J
    I -.Ongoing.-> I
    
    style E fill:#e1f5ff
    style H fill:#fff4e1
    style I fill:#e8f5e9
    style J fill:#fce4ec
```

## Intake Workflow

**Status:** 🚧 In development  
**Epic:** [Design and operationalise an intake process for VulnMapper](https://gitlab.com/groups/gitlab-com/gl-security/product-security/-/work_items/60). VulnMapper is an example tool we are using to build and test out this workflow.

### Purpose

The intake workflow is the entry point for tooling and automation work that teams want ProdSecEng's help with - including requests, ideas, and handover of existing tooling. This ensures we have a clear, repeatable process for evaluating requests and tool transfers before committing to ownership, and our customers (ProdSec) have clear expectations for maintenance going forward.

The intent of this workflow is to complete a technical assessment (so we understand user need, maintainability, architecture, tech stack) and strategic business assessment (so we understand if and how the need could be met in the GitLab product).

### When to Use Intake

Use the intake workflow when:

- A ProdSec team needs new tooling or automation built, and need support
- An existing tool or automation is being transferred to ProdSecEng for ownership
- A team wants to validate whether a tool idea aligns with product capabilities before building

### Intake Paths

There are two distinct intake paths, each with different evaluation criteria:

#### 1. Net-New Tooling/Automation Requests

**Use when:** A team identifies a need but hasn't built a solution yet.

**Key (technical and strategic) questions to answer:**

1. (Key stakeholders) Which ProdSec team requested this? Which ProdSec teams also share this problem or could benefit from a solution?
1. (Customer problem):
    - What problem needs to be solved? What outcome is needed? Is this a process, scalability, or a deliverable problem?
    - How critical is this problem to the requestor's or stakeholders' team mission?
    - Do we have evidence that GitLab customers share a similar problem?
1. (Requirements):
    - What does "done" look like?
    - What does an ideal solution look like? This can be described using ideal user flows, and/or as user requirements/capabilities.
1. (Business case)
    - What measurable outcome will this solution achieve? For example: Will it reduce manual effort?  Will it improve adoption of the product? Will it reduce the chance of process errors or control failures, or make these detectable?
    - What strategic company goals does this problem relate to?
1. (Solution validation):
    - What alternative solutions (within GitLab or otherwise) were explored? Did you know of any reason why this couldn't be built in the product?
    - Are there any design decisions that are already made (which would feed into technical requirements)? For example: Does the solution have to be built with a specific tech stack? Does it need to integrate with specific systems?

**Template (🚧 to be updated):** [automation_request.md](https://gitlab.com/gitlab-com/gl-security/product-security/product-security-engineering/product-security-engineering-team/-/blob/main/.gitlab/issue_templates/automation_request.md) (lightweight) or [product_security_requirement.md](https://gitlab.com/gitlab-com/gl-security/product-security/product-security-engineering/product-security-engineering-team/-/blob/main/.gitlab/issue_templates/product_security_requirement.md) (full)

#### 2. Existing Tool/Ownership Transfers

**Use when:** A tool already exists and the owning team would like to transfer it to ProdSecEng.

**Key (technical and strategic) questions to answer:**

1. (Key stakeholders) Which ProdSec team currently owns/uses this tool? Which other ProdSec teams also use it or depend on it?
1. (Customer problem & business process):
    - What problem does this tool solve? Is this a process, scalability, or a deliverable problem?
    - What business processes or workflows depend on it?
    - How critical is this tool to the current users' team mission? What happens if it becomes unavailable?
    - Do we have evidence that GitLab customers share a similar problem that this tool addresses?
1. (Current capabilities & requirements):
    - What does the tool currently do? Document existing functionality and user workflows.
    - What are the must-have capabilities that need to be maintained? What are nice-to-have enhancements?
    - What does "good enough" look like for ongoing maintenance?
1. (Business case & strategic fit)
    - What measurable outcome does this tool currently achieve? For example: Does it reduce manual effort? Does it prevent control failures or make them detectable?
    - What strategic company goals does this tool support?
    - Is there a path to integrate this into the GitLab product already? What's the customer or unique value proposition?
1. (Technical & operational assessment):
    - How does the tool work? This could be documented data flows, process flows, and/or architecture diagrams. 
    - What alternative solutions (within GitLab or otherwise) were explored? Did you know of any reason why this couldn't be built in the product?
    - What architecture design decisions were already made? For example: Why was the specific tech stack used selected? Why were specific integrations decided?
    - Does it meet ProdSecEng's minimum acceptance bar ([Good/Better/Best model](https://gitlab.com/gitlab-com/gl-security/product-security/product-security-engineering/product-security-engineering-team/-/issues/366))? If not, what improvements are needed?
    - What is the required SLO/RTO based on criticality?

**Template (🚧 to be updated):** [product_security_requirement.md](https://gitlab.com/gitlab-com/gl-security/product-security/product-security-engineering/product-security-engineering-team/-/blob/main/.gitlab/issue_templates/product_security_requirement.md)

### Intake Outputs

A completed intake produces the following artifacts:

| Artifact | Purpose | Example |
|----------|---------|---------|
| **Internal use case documentation** | Captures the customer problem, business process, user requirements and capabilities | Pending 🚧 |
| **Product fit assessment** | Captures the business case and strategic fit, and how the internal use case can serve the needs of external customers; Used to align with Product/Engineering roadmaps | Pending 🚧 |
| **Operational assessment** | Captures the technical and operational assessment (SLO/RTO, criticality rating, current state vs. minimum bar); Needed to maintain the tool in the short-term | Pending 🚧 |
| **Architectural decisions record (ADR)** | Captures detailed key design decisions, tech stack, data flows — stored centrally for future reference | Pending 🚧 |

These artifacts feed directly into the [Maintenance workflow](#maintenance-and-inventory-prioritisation-workflow) and inform prioritization for the [Co-create workflow](#co-create-workflow).

### How to Engage

Templates are currently being re-developed. 🚧 To engage with ProdSecEng in the meantime, you can:

1. **For net-new requests / ownership transfers:** Contact ProdSecEng leadership (@erica-anderson) to initiate the intake process
1. **For questions:** Reach out in `#security-capabilities-engineering` Slack channel and tag `@product-security-engineering`

## Maintenance and Inventory Prioritisation Workflow

**Status:** 🚧 In development  
**Epic:** [ProdSecEng Tooling and Automation Inventory Review](https://gitlab.com/groups/gitlab-com/gl-security/product-security/product-security-engineering/-/work_items/52)

### Purpose

The maintenance workflow is the foundational loop that runs continuously after intake and before sunsetting. It ensures ProdSecEng can effectively support existing tooling and automation while prioritizing work toward product integration.

### When Maintenance Applies

Maintenance applies to all tools and automation that ProdSecEng maintains, from the moment intake is complete until the tool enters the [Transition & Sunset workflow](#transition-and-sunset-workflow).

### Key Activities

- **Respond to issues:** Provide support within defined SLO/RTO
- **Keep tools operational:** Monitor uptime, address failures, apply security patches
- **Prioritize work:** Continuously assess which tools should move to co-create based on criticality, product readiness, and strategic alignment
- **Improve maintainability:** Incrementally bring tools up to the [Good/Better/Best standard](https://gitlab.com/gitlab-com/gl-security/product-security/product-security-engineering/product-security-engineering-team/-/issues/366)
- **Report capacity:** Report when team capacity constraints impact the ability to keep tools operational and/or incrementally improve them
- **Review inventory and re-assess:** This prevents "zombie tools" from consuming resources when stakeholders have moved to alternative solutions.

### Prioritization Framework

ProdSecEng uses the following criteria to prioritize maintenance work and co-create transitions:

| Criteria | Questions |
|----------|-----------|
| **Criticality** | How critical is this tool to ProdSec or GitLab's business? What happens if it goes down? |
| **Product Fit** | How well does this align with GitLab's product roadmap? Is there active Product/Engineering interest? |
| **Maintainability** | How much effort does this tool require to keep operational? Is it at risk of becoming unmaintainable? |
| **Strategic Alignment** | Does this support Security division or GitLab priorities? |
| **Customer Value** | Would customers benefit from this capability in the product? |

### Path-Forward Categories

Tools are categorized into one of the following path-forward categories:

- **Integrate:** Clear product fit, customer value, and Operating Model alignment. An Epic exists following the [Internal Co-Create process](/handbook/security/product-security/security-platforms-architecture/security-interlock/prodsec-to-product-workflow/internal-co-create) and an upcoming milestone is applied.
- **Maintain (KTLO):** Keep operational while meeting the tool's documented SLO & RTO. Feature requests are not accepted. Peer review of contributions are accepted.
- **Improve, then Integrate** or **Improve, then Maintain** When work is required to move a tool to a different Category. Feature requests are actively triaged and put on the backlog or closed.
- **Sunset:** Actively undergoing the Transition & Sunset workflow. Treated as "KTLO" until removed.
- **Redirect:** Ownership must transfer to another team. Feature requests are not accepted. SLO & RTO capped at "Low".

### SLO/RTO Commitments

SLO/RTO definitions are currently being considered. 🚧

ProdSecEng provides different levels of support based on tool criticality:

| Criticality | SLO (Response Time) | RTO (Recovery Time) | Example |
|-------------|---------------------|---------------------|---------|
| **Critical** | < 4 business hours | < 8 business hours | Tools blocking security releases or incident response |
| **High** | < 1 business day | < 2 business days | Tools supporting daily security operations |
| **Medium** | < 3 business days | < 1 week | Tools used weekly or monthly |
| **Low** | Best effort | Best effort | Experimental or rarely-used tools |

Notes: 

- Definitions:
  - Service Level Objective (SLO): the time within which we aim to triage and assign an open issue.
  - Recovery Time Objective (RTO): the time within which we aim to bring the tool back to functionality.
  - In both cases, the clock starts when an issue is opened.
- These are target commitments and may vary based on team capacity and competing priorities.
- These times apply only to issues which prevent the proper functionality of the tool
- "Business hours" are hours when a ProdSecEng team member is online. The team typically has coverage during 9-5 across all timezones, excluding weekends. ProdSecEng is not "on-call".
- Repeated inability to achieve the SLO or RTO serves as a signal to either:
  - Move a tool to the "Improve" Path-Forward Category to make it easier to maintain and recover, or
  - Adjust its Criticality downward if the current SLO & RTO misalign with department priorities.
- We don't commit to a Recovery Point Objective (RPO) - any amount of "data loss" is implicitly acceptable.

## Co-create Workflow

**Status:** 🚧 In development  
**Related Epic:** [Initial Contribution of VulnMapper Capabilities to Product](https://gitlab.com/groups/gitlab-com/gl-security/product-security/-/work_items/57)

### Purpose

The co-create workflow defines ProdSecEng's approach for collaboring with Engineering and Product to integrate internal security tooling capabilities into the GitLab product.

### The Two Loops

Co-create operates in two sequential loops:

```mermaid
graph LR
    A[Maintenance Workflow] --> B[Loop 1: Product Validation & PoC]
    B --> C[Loop 2: Product Integration]
    C --> D[Transition & Sunset Workflow]
    
    style B fill:#d1c4e9
    style C fill:#c8e6c9
```

#### Loop 1: Product Validation & Proof of Concept

**Goal:** Validate that the internal tool's capabilities align with product direction and demonstrate feasibility.

**Key activities:**

- Engage Product Management to validate use cases and product fit
- Engage Engineering to validate technical approach
- Align with any existing plans for delivering similar value or solving similar problems
- (Optional) Build proof of concept or prototype
- Refine scope based on feedback

**Outputs:**

- Validated product proposal
- Technical design document
- Stakeholder alignment

#### Loop 2: Product Integration

**Goal:** Contribute the capability into the GitLab product codebase.

**Key activities:**

- Implement feature following GitLab development processes
- Write tests and documentation
- Submit merge requests and iterate on code review
- Deploy to production

**Outputs:**

- Feature shipped in GitLab product
- Documentation published
- API/functionality available to customers

### Key Considerations

- **Feature parity:** Does the product feature need to match 100% of internal tool functionality, or is "good enough" acceptable?
- **Timeline:** How long will product integration take? Can the internal tool remain in maintenance mode during this period?
- **Stakeholder alignment:** Are Product, Engineering, and internal users aligned on scope and timeline? Have ProdSec been involved as internal testers (Customer Zero) to provide early feedback on the feature?

### Handoff to Transition & Sunset

Once the product feature is deployed to production, the co-create workflow hands off to the [Transition & Sunset workflow](#transition-and-sunset-workflow) to migrate internal users and decommission the internal tool.

## Transition and Sunset Workflow

**Status:** 🚧 In development

### Purpose

The transition and sunset workflow manages the migration of internal users from internal tooling to product features, and the decommissioning of internal tools that are no longer needed.

### When to Use Transition & Sunset

This workflow is triggered in two scenarios:

1. **After successful co-create:** A product feature has been shipped and internal users need to migrate from the internal tool to the product feature
2. **Direct sunset:** A tool is no longer needed (superseded by existing product capabilities, business need has changed, or tool is no longer used)

### Key Activities

#### For Post-Co-create Transitions

- **Plan migration:** Define migration timeline, communication plan, and success criteria
- **Migrate internal users:** Work with ProdSec teams to transition workflows to use the product feature
- **Validate feature parity:** Ensure the product feature meets internal user needs; address gaps if necessary
- **Monitor adoption:** Track usage of product feature vs. internal tool
- **Communicate sunset timeline:** Give stakeholders clear notice of when the internal tool will be decommissioned
- **Decommission infrastructure:** Shut down internal tool infrastructure, archive repositories, update documentation

#### For Direct Sunsets

- **Validate sunset decision:** Confirm with stakeholders that the tool is no longer needed
- **Identify alternative solutions:** Document what users should do instead (use existing product feature, use different tool, etc.)
- **Communicate sunset timeline:** Give stakeholders clear notice
- **Decommission infrastructure:** Shut down infrastructure, archive repositories, update documentation

### Key Considerations

- **Feature parity:** Is the product feature "good enough" or are there critical gaps that need to be addressed?
- **Timeline:** How much notice does ProdSec and other internal users need? Are there dependencies on the internal tool that need to be addressed first?
- **Rollback plan:** If the product feature has critical issues, can we temporarily keep the internal tool running?

### Outputs

- Internal tool sunsetted and infrastructure decommissioned
- ProdSec teams using product feature (for post-co-create transitions)
- Documentation updated to reflect new workflows
- Lessons learned documented

## Related Resources

- [Product Security Engineering Mission](/handbook/security/product-security/security-platforms-architecture/product-security-engineering/)
- [Security Interlock](/handbook/security/product-security/security-platforms-architecture/security-interlock/)
