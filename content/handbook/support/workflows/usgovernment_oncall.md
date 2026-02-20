---
title: How to Perform US Government On-Call Duties
category: On-call
description: "Describes the role and responsibilities for US Government On-Call rotation in Support Engineering"
---

## Introduction

Support Engineers in the US Government Emergencies rotation coordinate operational emergencies from GitLab customers.

The US Government Emergencies rotation is one of the rotations that make up [GitLab Support On-call](/handbook/support/on-call/).

## Things to Know

### US Government On-call

All customers that have purchased US Gov support receive "12x5 Emergency Support". Customers may purchase a "24x7 Emergency Support" add-on.

"12x5" Customers can page for [severity one](https://about.gitlab.com/support) issues on their Production instances Monday through Friday between the hours of 0500 and 1700 Pacific Time.

"24x7" customers can page for severity one or two issues on their Production instances at any time.

The current on-call schedule can be viewed in [PagerDuty](https://gitlab.pagerduty.com/schedules#P89ZYHZ)(Internal Link). The schedule is currently split into two 12 hour shifts: 5a-5p / 5p-5a (Pacific):

- Day shift: 05:00 - 17:00 PT
- Overnight: 17:00 - 05:00 PT

Customers are permitted to submit emergencies by email or the emergency form in the US Government support portal.

#### On-call Shift Coverage in US Government

In the event that a Support Engineer needs coverage for a scheduled On-call shift, open an issue in Support Team Meta using the `us-gov-oncall-coverage` template, and share the link with the team in Slack.

#### Emergencies outside on-call hours

If a 12x5 customer submits an emergency case outside the [working hours of Government Support](https://about.gitlab.com/support/us-government-support/#hours-of-operation) the following will occur:

- A slack notification will trigger in the #spt_us-government channel alerting the team to an off hours emergency and indicating follow-up is needed at the start of business hours
- The `Off hours emergency request` trigger will inform the ticket submitter that it is after hours and give them the option to either create an emergency case in Global support or wait for US Government support to follow-up at the next start of business hours. <!-- is this correct still?-->

##### Responding to after hours emergencies

Team members who are working after the 12x5 hours may opt to provide support for customers who are having a production emergency at the engineer's own discretion. When addressing these it is important to ensure the following is clear with the customer:

- They are not entitled to 24x7 support based on their subscription
- Emergency support is being provided as a one off exception based on the engineer's availability and future after hours support is not guaranteed

The responding engineer should also add their manager as a follower and indicate in an internal note that after hours support is being provided. This will help ensure the appropriate follow-up occurs with the customer's account team.
