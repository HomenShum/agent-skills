# Triage for a person and agents

Urgent means that waiting has a cost soon. Important means that it moves the result you chose. A loud message is often neither.

## Sort first, then assign

| Quadrant | Who | Example |
|---|---|---|
| Urgent and important | The person decides. An agent gathers facts and drafts options | A release is failing: roll back or fix forward? |
| Important, can wait | The person, in the protected block | The redesign |
| Urgent, less important | An agent, inside written limits | Re-run a failed job, collect logs, draft a reply |
| Neither | Batch, automate, or drop | A weekly report nobody opens |

## What an agent may take

An agent can own a task when all of these are true:

1. "Done" can be checked without asking the person.
2. The files and systems it may change are listed.
3. A mistake can be undone.
4. It has a stop time.

If the third is false, the agent prepares and the person acts. Sending a message, spending money, publishing, merging, and deleting usually belong here.

## How an agent asks

```markdown
Need: <decision in one line>
Default: <what I will do if you do not answer by <time>, and why it is safe>
Options: <a> or <b>, one line each
Blocked: <what waits> | Still running: <what does not>
```

If there is no safe default, the agent says so and waits. Silence is never approval for something that cannot be undone.

Collect these requests and answer them at two or three fixed times a day. If the same question comes three times, write the answer into the brief.

## Signs that triage is failing

- The person approves things without reading them. Fewer things should need approval.
- The three-hour block has moved twice this week.
- Agents finish work that nobody asked for.
- Everything is marked urgent. Ask what happens if it waits until tomorrow.
