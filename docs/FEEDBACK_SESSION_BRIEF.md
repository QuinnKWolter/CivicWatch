# CivicWatch: Mid-Fidelity Prototype Feedback Session

**Assignment:** Group feedback session, 20 points<br>
**Due:** November 11<br>
**Session length:** 15 minutes<br>
**Artefact:** Interactive Claims page with Original and Focused presentations<br>
**Branch:** `feature/claim-network`

## Project context

CivicWatch is an exploration interface for state legislative speech. The Claims page explores how a user might move between a fact-checked claim, the legislators associated with that claim, and the posts underlying those associations.

For this session, we are treating the page as a mid-fidelity prototype. Its purpose is to support feedback on information architecture, visual hierarchy, navigation, and evidence interpretation. The interface works, but its legislative activity is simulated. We are not presenting the displayed associations as research findings.

The working audience assumption for this session is a user who wants to understand which legislators posted about a claim and inspect the supporting material. We would like feedback on whether this is a sufficiently specific task to guide the interface.

## The artefact

The prototype is available at:

- Original: <http://127.0.0.1:5173/claims>
- Focused: <http://127.0.0.1:5173/claims?view=focused>

These are local addresses and require the application to be running on the presentation machine. The page provides tabs for comparing both presentations while preserving the current claim and filter selections.

### Data and scope

The demonstration contains:

| Record type | Count | Status |
|---|---:|---|
| Claim clusters | 10 | Groups of related fact-check records |
| Fact-check records | 103 | Saved records identified in the fixture as Google Fact Check API results |
| Legislators | 76 | Synthetic identities |
| Posts | 154 | Synthetic text, dates, activity, and stance assignments |

The topics are Health, Government Operations, and Civil Rights. Synthetic posts span 2020–2021. Fact-check records include publisher, claim text, rating, dates where available, and links to published reviews.

The page reads a bundled dataset through the CivicWatch API. It does not retrieve fresh Google results or match the PostgreSQL corpus to claims at runtime. Selecting a claim or filter updates the displayed information using the loaded dataset.

The key relationship is:

```text
Synthetic legislator → synthetic post → claim cluster → published fact-check records
```

A post is associated with a claim cluster, rather than a verified match to an individual fact-check. Stances are assigned in the demonstration data. The graph represents associations; it does not establish influence or a chronological chain of transmission.

### Original presentation

The Original tab displays a topic-and-claim picker above a radial network. The selected claim appears in the center, with legislators arranged around it. Selecting a legislator opens their associated claims; selecting a connecting line opens the matching posts.

The right panel combines claim or legislator statistics, selected posts, fact-checks, and a ranked legislator list. This provides substantial context at once, but creates a long column and several competing places to look.

### Focused presentation

The Focused tab tests a different hierarchy:

- A compact claim selector replaces the full collection of claim chips.
- The selected claim and filtered counts appear directly above the graph.
- Posts, Fact-checks, and People occupy separate detail panels, with one visible at a time.
- Selecting a graph connection opens its posts directly.
- The People panel supports search by name or state.
- Party drilldown scopes the summary and people list to the selected party.
- Dataset totals are available through an expandable summary.

The design goal is to keep the current task visible while allowing users to request additional context. The two presentations are alternatives for discussion; we have not established through user testing that Focused is more effective.

### Reading the graph

Node colors and initials identify party. Line width represents post count, and line style indicates spreading, debunking, or neutral mentions. Period controls filter activity, and neutral mentions can be included or excluded. Top 20 and By party controls provide different levels of aggregation.

Individual connections display the most frequent stance among their posts. Their tooltips and post lists provide the fuller breakdown. Line widths rescale within each graph, so equal-looking lines across different selections may represent different counts. These interpretation issues are appropriate topics for feedback.

## Session goal

Our primary goal is to assess whether the information hierarchy helps users move from a claim to a person, then to posts and published fact-checks, without losing context or becoming overwhelmed.

We want to understand what should remain visible, what can be revealed on request, and whether the distinction between simulated activity and published evidence is clear.

## Opening statement

> We are developing CivicWatch to help users explore state legislative speech. Today we are bringing a mid-fidelity prototype of its Claims page. It uses real fact-check records alongside synthetic legislators and posts so we can discuss the interface without treating simulated associations as findings. We have two presentations of the same data. We would like feedback on the information hierarchy, the graph interactions, and how clearly the page communicates what its evidence supports.

## Demonstration task

> Find the stimulus-check claim, inspect one person's posts, and locate a published fact-check about that claim cluster.

The stimulus-check cluster is useful because it contains enough activity to exercise the Top 20 limit, party grouping, and longer people list.

The demonstration will follow this sequence:

1. Select Stimulus checks in the Original presentation.
2. Explain the graph briefly and open one connection's posts.
3. Locate the cluster's published fact-checks.
4. Switch to Focused and show how the same information is organized.
5. Invite discussion of the tradeoff between immediate visibility and revealing details on request.

We will keep this walkthrough short and avoid a tour of unrelated app features.

## Questions for feedback

1. **Information hierarchy:** What should users see immediately, and what can wait until they select something? Does separating Posts, Fact-checks, and People make the task clearer, or conceal useful context?
2. **Interaction clarity:** Is the distinction between selecting a person and selecting a connecting line understandable? Where would a user need more guidance?
3. **Evidence interpretation:** Does the interface distinguish a cluster's published fact-checks from evidence about an individual post? Could the graph suggest a stronger relationship than the data supports?

If time permits, we will also ask whether the intended audience and task are specific enough, and whether party color, stance styling, and line width are understandable without extensive explanation.

## Team roles

Assign names before the session. Roles can be combined if the team has fewer than three presenters.

| Role | Responsibility | Assigned member |
|---|---|---|
| Facilitator | Introduce the context, state the questions, guide discussion, and watch the time | To assign |
| Demo driver | Operate the prototype and show relevant interactions as questions arise | To assign |
| Note-taker | Capture observations, reasoning, and points requiring clarification | To assign |

All members should participate in the discussion. The facilitator should leave room for follow-up questions rather than moving through the agenda mechanically.

## Fifteen-minute agenda

| Time | Activity |
|---|---|
| 0–2 minutes | Explain project context, the prototype's scope, data limitations, and session goal |
| 2–5 minutes | Demonstrate the task and compare the two presentations |
| 5–11 minutes | Discuss the three core questions and ask follow-ups |
| 11–13 minutes | Clarify ambiguous observations and ask which issue deserves priority |
| 13–15 minutes | Check our understanding of the discussion and identify the most useful direction to investigate |

## Readiness against the rubric

| Criterion | Preparation evidence | What remains dependent on the session |
|---|---|---|
| Preparation and artefact quality — 5 points | A working mid-fidelity prototype, two comparable presentations, a concrete task, and explicit data limitations | Arriving with a reliable demonstration and a clear purpose |
| Clarity of goals and context — 5 points | An opening statement, a focused session goal, and three specific questions | Communicating these clearly and keeping discussion grounded in the project |
| Engagement — 5 points | Assigned roles and time reserved for dialogue | Asking follow-ups, taking notes, clarifying ambiguity, and responding thoughtfully |
| Reflection — 5 points | Time reserved to check understanding and discuss priorities | Demonstrating reflection in response to the feedback actually received |

The prototype provides strong evidence for the artefact criterion. A total score cannot be established in advance because the remaining criteria depend on how the team leads and participates in the session.

## Pre-session checklist

- Assign team members to roles and rehearse the opening and demonstration.
- Start the application with `pnpm run start:local` and verify both Claims tabs on the presentation machine.
- Confirm that claim selection, connection posts, fact-check links, and tab switching work.
- Prepare backup screenshots of both presentations in case the live demonstration is unavailable.
- Keep the three feedback questions visible to the team.
- Prepare a shared place for the note-taker to record observations.
- State the synthetic-data limitation before interpreting any graph patterns.
- Rehearse to leave most of the session available for discussion.

The current implementation has passed type checks, the production build, all 11 existing tests, and browser checks covering tab switching, selection preservation, search, party drilldown, connection posts, and mobile page overflow. These checks establish technical readiness for the demonstration; they do not replace usability evaluation.
