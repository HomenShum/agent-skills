# Report-card schema: Antecedent → Action → Advancement

Every report card records one causal chain, in this order:

| Field | Heading | Plain-English subtitle | Content |
|---|---|---|---|
| `antecedent` | Antecedent | What happened & why | The trigger, problem or starting condition, and why it mattered |
| `action` | Action | What was done | The response to that antecedent |
| `advancement` | Advancement | What changed & what's next | The observed result, remaining uncertainty, and the next step |

All three fields are required and must contain non-empty text. Use only sourced facts. If a cause, action or result is unknown, say so; do not invent a link between events. Separate hypotheses from observed facts. If nothing was done, explain why. Keep planned work in Advancement and describe it as planned.

Synthetic example:

```json
{
  "title": "Two checks still block the release",
  "antecedent": "Yesterday six checks were blocked, so the release was on hold.",
  "action": "Four of the six blocked checks were fixed overnight.",
  "advancement": "Two checks still block the release. Hold it until both are clear."
}
```

In HTML, each field is a `div` with `data-phase` set to the field name. It contains an `h3` with the heading, a `p.phase-label` with the plain-English subtitle, and the content. See [the template](widget-template.html). If one card covers several independent lanes, give each lane its own complete sequence, or split the lanes into separate cards.

## Handwritten journal page

The same three sections can be copied onto one journal page, top to bottom:

```text
Date: ____________    Topic: ____________

1. Antecedent — What happened & why
   ____________________________________
                 ↓
2. Action — What was done
   ____________________________________
                 ↓
3. Advancement — What changed & what's next
   ____________________________________
```

Keep the sections stacked in a single column, with short sentences and a thin divider between them. The next entry can start from the previous entry's unfinished next step, so the journal preserves why each change happened.
