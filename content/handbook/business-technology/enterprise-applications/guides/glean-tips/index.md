---
title: "Glean Tips & Tutorials"
description: "Quick video guides and practical tips to help you get the most out of Glean, GitLab's AI Knowledge Platform."
---

{{% alert color="info" %}}

For comprehensive documentation on what Glean is, see the [Glean End User Guide](/handbook/business-technology/enterprise-applications/guides/glean-guide/).
{{% /alert %}}

## Getting Started

### How to Access Glean

**What you'll learn:**

- Logging in with Okta, app.glean.com, and mobile app
- Navigating the Glean interface for the first time
- Installing and using the Chrome browser extension

**Quick Tips:**

- Install on mobile for on-the-go searching
- Join [#glean-community](https://gitlab.enterprise.slack.com/archives/C0A897TSKNG) for questions

<div style="padding:56.25% 0 0 0;position:relative;">
  <iframe src="https://www.youtube.com/embed/Tkult5xOEk0" 
    frameborder="0"
    allow="autoplay; fullscreen; picture-in-picture"
    style="position:absolute;top:0;left:0;width:100%;height:100%;"
    title="Descriptive Video Title"></iframe>
</div>

### Search vs Assistant (Chat)

**What you'll learn:**

- When to use Search (finding specific documents, people, info)
- When to use Assistant/Chat (getting AI-generated answers and summaries)
- Examples of each in action

**Quick Tips:**

- Use Search when you know what you're looking for: "AMER swag process", customer names, specific documents
- Use Assistant when you want an answer: "How do I submit expenses?", "What's my Parental Leave policy?"

<div style="padding:56.25% 0 0 0;position:relative;">
  <iframe src="https://www.youtube.com/embed/dZY47FKcVfc" 
    frameborder="0"
    allow="autoplay; fullscreen; picture-in-picture"
    style="position:absolute;top:0;left:0;width:100%;height:100%;"
    title="Search vs Assistant - Know the Difference"></iframe>
</div>

## Advanced Search Techniques

### Advanced Search Filters

**What you'll learn:**

- What systems Glean searches (Handbook, Slack, Salesforce, GitLab, Google Workspace, etc.)
- Using search filters to narrow results
- Combining multiple filters for precision

**Quick Tips:**

- Filter by source: `app:slack`, `app:gitlab`, `app:drive`
- Filter by date: `updated:today`, `updated:past_2_weeks`
- Filter by type: `type:issue`, `type:email`
- Combine filters: `customer-name app:salesforce updated:>7d`

### Fast Mode vs Thinking Mode vs Deep Research

**What you'll learn:**

- Understanding the three modes and when to use each
- How to switch between modes

**Quick Tips:**

- **Fast Mode (Default):** Use by default for your searches - document lookup, Q&A, summaries, drafting
  - _"Find expense policy", "Summarize this meeting", "Draft email response"_
- **Thinking Mode:** Use it for complex analysis requiring deep reasoning
  - _"Compare Q3 and Q4 approaches and recommend changes with trade-offs"_
- **Deep Research:** Use when you need a comprehensive report from multiple sources
  - _"Analyze our sales strategy across all customer segments and provide comprehensive recommendations"_

<div style="padding:56.25% 0 0 0;position:relative;">
  <iframe src="https://www.youtube.com/embed/FaRFgF39W5Y" 
    frameborder="0"
    allow="autoplay; fullscreen; picture-in-picture"
    style="position:absolute;top:0;left:0;width:100%;height:100%;"
    title="Chat Modes"></iframe>
</div>

### GoLinks

**What you'll learn:**

- How to create custom shortcuts (GoLinks) for frequently accessed resources
- Where GoLinks work (Glean search and browser address bar)
- How to find and use existing GoLinks created by others
- When GoLinks are most useful (frequently shared resources, common processes)

**How to Create a GoLink**

From a search result:

- Search for the document or page
- Click the three dots (⋮) on the result
- Select "Create Go Link"
- Choose your shortcut name
- Expand "More options" if needed to set as "Unlisted" (Unlisted Go Links won’t appear for others anywhere in Glean. They can still be used by anyone you share the link with)
- Create

Create directly:

- From the Glean homepage, click "New" in the top-right corner
- Select "Go Link"
- Enter the destination URL
- Choose your shortcut name
- Expand "More options" if needed to set as "Unlisted" (Unlisted Go Links won’t appear for others anywhere in Glean. They can still be used by anyone you share the link with)
- Create

**Quick Tips:**

- Install the Glean browser extension to use GoLinks in your browser address bar
- Use team conventions: if your team calls it "the playbook," make it go/playbook
- Browse existing GoLinks before creating new ones to avoid duplicates - see the [complete list here](https://app.glean.com/knowledge/golinks)
- GoLinks work in Glean search and your browser address bar (type go/expenses and press Enter)

{{% alert color="warning" %}}
**Important Guidelines:**

- **Never point GoLinks to Slack threads or posts** - Slack content expires after 90 days and your GoLink will break.
- **Work content only** - Don't create GoLinks for memes, YouTube videos, personal content, or non-work resources.
- **Be specific and clear** - Future you (and related team members) should immediately understand what the GoLink leads to.
{{% /alert %}}

<div style="padding:56.25% 0 0 0;position:relative;">
  <iframe src="https://www.youtube.com/embed/dh4K5-fTmf0"
    frameborder="0"
    allow="autoplay; fullscreen; picture-in-picture"
    style="position:absolute;top:0;left:0;width:100%;height:100%;"
    title="GoLinks"></iframe>
</div>

## Tips & Best Practices

### Search Best Practices

**Write clear, specific queries:**

- Include product names, customer names, or system names
- Use natural language: "How do I...?", "What's the process for...?"
- Start simple, add filters if needed

**Verify sources:**

- Always check where information comes from
- Open cited sources before using in customer-facing materials
- Cross-reference for critical decisions

**Use quotation marks:**

- Put exact phrases in quotes for precise matching
- Example: "expense reimbursement policy" finds that exact phrase

### Chat/Assistant Best Practices

**Ask clear questions:**

- End questions with a question mark (?)
- Include relevant context: "Can you find recent support tickets from Zendesk for CustomerX?"
- Specify systems when needed: "Search Slack for discussions about ProjectY"

**Verify AI answers:**

- Check cited sources before acting on information
- Especially important for customer-facing content or policy decisions
- Sources are linked in every AI response

## Need Help?

Can't find what you're looking for in these videos?

- Check the [Glean End User Guide](/handbook/business-technology/enterprise-applications/guides/glean-guide/) for detailed documentation
- Ask in [#glean-community](https://gitlab.enterprise.slack.com/archives/C0A897TSKNG) on Slack
- Tag @glean-admin for technical issues

---

**Videos are added as they're created - check back regularly for new content!**
