---
title: "Success Plans"
description: "A success plan is a roadmap that connects a customer's desired business outcomes to GitLab solutions. It is a living document, developed by the CSM."
---

View the [CSM Handbook homepage](/handbook/customer-success/csm/) for additional CSM-related handbook pages.

---

## New to success plans? Start here

A success plan is the roadmap for achieving a customer's business objectives using GitLab. It is the foundation of every CSM engagement — built with the customer, and maintained throughout the relationship.

There are three things to understand before you build one:

| Concept | What it is |
|---|---|
| **Objective** | A customer business outcome — with a clear goal, measurable success criteria, owners, and a timeline. |
| **Initiative** | An action plan that supports an objective. Focused on the "how." |
| **Verifiable Outcome (VO)** | An objective that is formally tracked, customer-validated, and reported quarterly. Must be [SMART](#what-makes-a-good-vo). |

**Ready to build?** Jump to [Building your success plan](#building-your-success-plan).

Want the full conceptual introduction to Verifiable Outcomes first? See the video below (GitLab Unfiltered account required):

<figure class="video_container">
  <iframe src="https://www.youtube.com/embed/i3n4cMMIJz8" frameborder="0" allowfullscreen="true"> </iframe>
</figure>

---

## Building your success plan

Success plans live in a GitLab customer collaboration group shared with your customer. Objectives are epics. Initiatives are issues. The [Success Plan Viewer](https://success-plan-viewer-c27524.gitlab.io/group) reads directly from this group — no additional tooling or pipeline setup required.

> **Where to create your group:** Customer collaboration groups live in the [account-management](https://gitlab.com/gitlab-com/account-management) group under your region: **Western North America**, **Eastern North America**, **EMEA**, or **APAC**. Ask your CSM manager if you are unsure.

---

### Step 1 — Create an objective epic

Each customer objective is a **GitLab epic** in the customer collaboration group. Use the [objective epic template](#objective-epic-template) to get started quickly.

Every objective epic requires:

**Three labels — all must be present or the epic will not appear in reporting:**

| Label | What to set |
|---|---|
| `~SP Objective` | Always required — no value needed |
| `~SP Objective::Status::` | `Not Started` · `On Track` · `Watchpoint` · `Concern` · `Closed Success` |
| `~Verifiable Outcome::` | `Proposed` · `Accepted` · `Delivered` · `Verified` |

**One use case label:**
`~UseCase::` — pick one: `AI` · `CD` · `CI` · `Dedicated` · `Developer Experience` · `Infrastructure` · `Other` · `Plan` · `SCM` · `Security`

**Optional labels:**
`~Priority::` (`Low` · `Medium` · `High`) · `~Success Accelerator` (for Success Tier adoption accelerators)

**A due date** — treated as the target completion date in reporting.

**Two required description sections** — use exact headers, as they are parsed by the Success Plan Viewer:

- `## Summary` — What the customer is trying to achieve and why it matters to their business. Write for a stakeholder audience. Optionally add `### Successes` and `### Risks` subsections.
- `## Success Criteria` — Measurable bullet points that define completion.

#### Objective epic template

Copy this into your epic description to start from the right structure:

```markdown
## Summary

[What is the customer trying to achieve, and why does it matter to their business?
Write for an executive stakeholder — focus on business impact, not GitLab features.]

### Successes

- [Key wins achieved so far]

### Risks

- [Blockers, dependencies, or concerns]

## Success Criteria

- [Specific, measurable condition #1 — include baseline, target, and date]
- [Specific, measurable condition #2]
```

---

### Step 2 — Add initiative issues

Each initiative is a **GitLab issue** inside the objective's epic. Every initiative issue should have:

- An `## Update` section — current status, progress against success criteria, next steps
- A due date
- At least one assignee (GitLab DRI; add customer-side DRI where applicable)
- A status label: `~SP Initiative::Status::` `Not Started` · `On Track` · `Watchpoint` · `Concern`

For Enablement Plan initiatives, also add `~EP Initiative::Status::` `On Track` · `Watchpoint` · `Concern` · `Proposal`.

---

### Step 3 — Advance the VO lifecycle

Update the `~Verifiable Outcome::` label as work progresses. The SPV dashboard is live data — do not batch updates at quarter-end.

| Stage | Label | When to apply |
|---|---|---|
| **Proposed** | `~Verifiable Outcome::Proposed` | VO identified; drafting internally before customer presentation |
| **Accepted** | `~Verifiable Outcome::Accepted` | Customer aligned on objective, baseline, success criteria, and timeline |
| **Delivered** | `~Verifiable Outcome::Delivered` | Work complete on GitLab's side |
| **Verified** | `~Verifiable Outcome::Verified` | Customer has explicitly confirmed successful completion *(preferred)* |

---

### Step 4 — Close out a completed VO

All three steps are required, in order. Skipping any step causes reporting errors.

1. Set `~SP Objective::Status::Closed Success`
2. Set `~Verifiable Outcome::Verified` (or `::Delivered` if customer confirmation is not available)
3. **Close the epic**

---

## Quarterly VO tracking

VO completion is reported quarterly through the [Success Plan Viewer](https://success-plan-viewer-c27524.gitlab.io/group), which reads live from your customer collaboration group.

**Each quarter, you are responsible for:**

- All active VO epics have the three required labels applied
- Initiative `## Update` sections are kept current — the dashboard is live, not a snapshot
- Lifecycle labels are advanced in real time as work progresses
- Completed VOs are fully closed out before the quarterly reporting deadline

**Add the SPV link to these three places for easy stakeholder access:**

- Gainsight Success Plan Link field (Plan info tab)
- Your internal customer Slack channel topic
- Your customer collaboration project README (customer view version)

---

## What makes a good VO?

A VO must be **SMART**: Specific, Measurable, Attainable, Relevant, Time-bound.

Every VO needs: a **baseline** (where you are today), **success criteria** (how you'll know you're done), **business impact** (in the customer's language), and a **timeline**.

**Within-quarter VO examples:**

| VO | Baseline | Success Criteria | Timeframe | Business Impact |
|---|---|---|---|---|
| Deliver Compliance Policies workshop | Team has not used Compliance Pipelines; no enforced policy framework in place | Workshop delivered to security and engineering leads; customer confirms understanding of policy enforcement model | Within the quarter | Reduces compliance risk and manual audit overhead; customer team can enforce standards without relying on individual developer behavior |
| Enable DAP and review promotional credits | Customer is unaware of DAP capabilities or available promotional credits | Top 5 DAP use cases walkthrough completed; promotional credits reviewed and applied or a plan confirmed with the customer | Within the quarter | Customer can immediately leverage credits to drive adoption; reduces time to value for DAP investment |
| Onboard new development team to GitLab CI/CD | New team of 12 developers has no CI/CD pipelines in GitLab | All 12 developers have completed onboarding; at least one pipeline running in each team member's project | Within the quarter | Reduces manual deployment steps; team is unblocked and self-sufficient on GitLab CI/CD |
| Complete GitLab Duo pilot with platform team | No Duo usage in the account; pilot group identified but not started | Duo enabled for pilot group; kickoff and use case walkthrough completed; customer provides initial feedback on adoption | Within the quarter | Builds internal champions for Duo expansion; positions customer to evaluate broader rollout with confidence |
| Resolve critical pipeline reliability issue | Customer-reported pipeline failure rate of ~30% on main branch, blocking releases | Failure rate reduced to under 5%; root cause documented and shared with customer engineering lead | Within the quarter | Unblocks release cycle; reduces developer frustration and time lost to debugging flaky pipelines |

**Discovery tips:**

- Ask open-ended TED questions: *"Tell me about your team's priorities... Explain how... Describe what..."*
- Reference investor reports, press releases, and GitLab case studies to frame business impact
- Use GitLab Duo to test whether your criteria are truly SMART
- The [continuous triage bot](https://gitlab.com/gitlab-com/account-management/continuous-planning-triage/) reviews open objectives weekly and suggests SMART criteria when draft success criteria exist

For additional discovery questions and techniques, see [Questions & Techniques for Success Plan Discovery](/handbook/customer-success/csm/success-plans/questions-techniques/).

---

## Troubleshooting

### VO not appearing in reports?

| Symptom | Fix |
|---|---|
| Work item is an issue, not an epic | Promote it to an epic |
| Missing `~SP Objective` label | Add it to the epic |
| Missing `~SP Objective::Status::` label | Add the appropriate status value |
| Missing `~Verifiable Outcome::` label | Add the appropriate stage value |
| Epic not closed | Complete all three closeout steps |
| Labels updated but epic still open, or epic closed but labels not updated | Ensure all three closeout steps are done in order |

---

## Success plan lifecycle

Success plans span the full customer journey. Here is where the CSM's role fits in:

| Phase | Who leads | What happens |
|---|---|---|
| **Pre-sales** | SA + AE | Customer objectives are documented and used to demonstrate GitLab value. See the [mutual customer success plan process](/handbook/solutions-architects/sa-practices/customer-success-plan/). |
| **Post-sales / Onboarding** | CSM | CSM reviews objectives, validates accuracy, and adds initiatives for enablement and implementation. Full alignment on what comes next and who owns it. |
| **Ongoing engagement** | CSM | Success plan anchors every [cadence call](/handbook/customer-success/csm/cadence-calls/) and [business review](/handbook/customer-success/csm/ebr/). Cadence calls drive week-to-week progress; business reviews assess strategy and surface new objectives. |

---

## Gainsight

GitLab.com is the source of truth for success plans. Gainsight reflects it and enables pattern analysis across the full book of business.

Key customer interactions — calls, meetings, milestone updates — are logged in Gainsight timeline. Objectives created in GitLab are reflected in Gainsight; when closed, they are updated in both.

For detailed guidance on Gainsight workflows, see [Using Gainsight as a CSM](/handbook/customer-success/csm/gainsight/).

**Phase 1 — Success Plan Viewer (current):** Quarterly VO tracking is available now via the [Success Plan Viewer](https://success-plan-viewer-c27524.gitlab.io/group). No manual Gainsight data entry is required for VO tracking.

**Phase 2 — Gainsight integration (planned):** Full VO reporting within Gainsight is in development. This page will be updated when available.
