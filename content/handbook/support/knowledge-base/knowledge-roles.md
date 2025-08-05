---
title: Knowledge Roles, Permissions, and Responsibilities
description: Knowledge Roles and Permissions
---

 Most Knowledge Base tasks are performed within the Zendesk platform (Support and Knowledge Portal). However, some tasks by Knowledge Admins will require manual work outside of Zendesk.

{{< cardpane >}}
{{% card header="**Knowledge Contributors (Support Engineers, Everyone)**" %}}

| Task | Executed In |
|------|---------|
| Create (draft) articles | Zendesk Knowledge|
| Modify (update) articles | Zendesk Knowledge |
| Link Knowledge article in a Ticket | Zendesk Support |

{{% /card %}}

{{% card header="**Technical Reviewers**" %}}

| Task | Executed In |
|------|---------|
| Review/Approve articles | Zendesk Knowledge |
| Publish articles | Zendesk Knowledge |
| Create (draft) articles | Zendesk Knowledge |
| Modify (update) articles | Zendesk Knowledge |
| Link Knowledge articles in Zendesk ticket | Zendesk Support |
| Add / Remove Guide Permissions | `support-team.yaml` See: [support-team-yaml docs](/handbook/security/customer-support-operations/docs/gitlab/support-team-yaml-files) |
| Archive articles | Zendesk Knowledge |

{{% /card %}}

{{% card header="**Knowledge Champions**" %}}

| Task | Executed In |
|------|---------|
| Create (draft) articles | Zendesk Knowledge|
| Modify (update) articles | Zendesk Knowledge |
| Review/Approve articles | Zendesk Knowledge |
| Link Knowledge articles in Zendesk ticket | Zendesk Support |
| Add / Remove Guide Permissions | `support-team.yaml` See: [support-team-yaml docs](/handbook/security/customer-support-operations/docs/gitlab/support-team-yaml-files) |

{{% /card %}}

{{% card header="**Knowledge Admins (Customer Support Operations)**" %}}

| Task | Executed In |
|------|---------|
| Restore articles | [Feature Request](https://gitlab.com/gitlab-com/gl-security/corp/cust-support-ops/issue-tracker/-/issues/new?description_template=Feature) |
| Delete articles | Have Knowledge Champion archive, [Feature Request Issue](https://gitlab.com/gitlab-com/gl-security/corp/cust-support-ops/issue-tracker/-/issues/new?description_template=Feature) to have it permanently deleted |
| History of articles | Zendesk Knowledge (Changelog, available to everyone)|
| Creating permission sets | [Feature Request](https://gitlab.com/gitlab-com/gl-security/corp/cust-support-ops/issue-tracker/-/issues/new?issuable_template=Feature) with Customer Support Operations |
| Create (draft) articles | Zendesk Knowledge |
| Modify (update) articles | Zendesk Knowledge |
| Link Knowledge articles | Zendesk Support |
| Create section | [Feature Request](https://gitlab.com/gitlab-com/gl-security/corp/cust-support-ops/issue-tracker/-/issues/new?issuable_template=Feature) with Customer Support Operations |
| Update section | [Feature Request](https://gitlab.com/gitlab-com/gl-security/corp/cust-support-ops/issue-tracker/-/issues/new?issuable_template=Feature) with Customer Support Operations |
| Delete section | [Feature Request](https://gitlab.com/gitlab-com/gl-security/corp/cust-support-ops/issue-tracker/-/issues/new?issuable_template=Feature) with Customer Support Operations |

{{% /card %}}
{{< /cardpane >}}
