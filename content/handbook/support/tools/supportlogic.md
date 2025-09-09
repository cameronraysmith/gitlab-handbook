---
title: SupportLogic
description: How GitLab Customer Support uses SupportLogic
---

[SupportLogic](https://www.supportlogic.com/) is a support experience management platform that uses
predictive and generative AI to help companies improve their customer support operations and
maximize revenue retention.

Currently, at GitLab we use SupportLogic for:

- Ticket notifications and alerts.
- Sentiment analysis.
- Identifying tickets that are likely to escalate.

We are still exploring and identifying other use cases for SupportLogic.

## Getting started

Training to get started will be made available soon.

## Use cases

### Ticket notifications and alerts

{{% alert title="Applicable for" color="primary" %}}

- Support engineers
- Support managers

{{% /alert %}}

[My Alerts](https://gitlab.supportlogic.io/support/alerts) (GitLab SupportLogic) can be configured
to send notifications and alerts based on conditions you define. Some example use cases are:

- Notification when a new ticket is submitted by specific customers.
- Alerts when a customer uses profanity in a ticket assigned to one of your direct reports.
- Alert for tickets where the customer has responded and we have taken no action after 7 days

<details>
  <summary markdown="span">Stale NRT alert configuration</summary>

A "stale NRT" alert can be configured for any tickets where the customer has responded, 7 days have passed and we have not responded to them.

NOTE: The following instructions assume you have already set up appropriate virtual teams of Support Engineers in SupportLogic.

To set up this alert:

1. Go to My Alerts in SupportLogic
1. Click on + New Alert
1. Select Standard Alert and press Create
1. Give the Alert a name by clicking on the pencil beside the default `Alert x` name
1. Leave the Trigger configuration set to `all` conditions
1. Click on the Support Engineer Alert Condition on the right hand side panel and find your virtual team, or the virtual team you want to monitor. Click on that team and it will be added as condition 1
1. Click the Last Ticket Activity Alert Condition on the right hand side panel and select Inbound
1. Populate the `and was __ hours ago` section with 168 (this is 7 days)
1. Drag that condition into the box for the 2nd trigger condition
1. In Notification Method - we only have the ability to alert using email, so select Send alerts to me via Email
1. You can add additional recipients if desired
1. Choose whether you also want to alert the ticket owner (assignee) or not
1. The default Payload gives sufficient information in the email alert, but if you want to add additional details, you can add these

The following image shows the configuration.

![Stale NRT Alert configuration](/images/support/supportlogic-stale-nrt-alert.png)

</details>

SupportLogic KB: https://support.supportlogic.com/support/solutions/articles/73000566779-my-alerts

### Ticket sentiment analysis and management

{{% alert title="Applicable for" color="primary" %}}

- Support managers

{{% /alert %}}

The [Console](https://gitlab.supportlogic.io/support/console) (GitLab SupportLogic) provides an
overview of tickets highlighted by SupportLogic through sentiment analysis.

The [Backlog](https://gitlab.supportlogic.io/support/tickets) (GitLab SupportLogic) page helps with
ticket management by showing a list of tickets based on the filters you set.

### Tracking ticket escalations

{{% alert title="Applicable for" color="primary" %}}

- Support managers

{{% /alert %}}

SupportLogic offers an [Escalations Board](https://gitlab.supportlogic.io/support/escalations-board)
(GitLab SupportLogic) that tracks tickets which have been marked as:

- **Likely to Escalate**: Predicted by sentiment analysis as likely to lead to a customer escalation.
- **Escalation Request**: Customer has used language requesting for some form of escalation.
- **Active Escalation**: Tickets which have been [STARred](/handbook/support/internal-support/support-ticket-attention-requests/).
