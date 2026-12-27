---
name: two-layer-status-widget
description: "Use when a reader needs one at-a-glance status number or state and a tap-to-expand report deck with concise evidence, swipe and keyboard navigation, and explicit actions in one self-contained HTML file."
---
# Two-layer status widget

A release owner opens a report on a phone between two meetings. They need one answer: is anything blocked? The measurements matter only if the answer is yes. A long page hides that answer, and a bare number cannot be checked.

This skill builds one HTML file with two layers:

- **Layer 1, the tile.** One number or state, readable in a second, like a watch face. It stays on screen while the page scrolls.
- **Layer 2, the deck.** Tap the tile to open a short stack of full-screen cards, like a year-in-review story. Swipe, tap, or use the arrow keys.

## When to use it

- Use it when one state drives one decision and the reader is often on a phone.
- Skip it when the reader needs a full report, a per-case comparison, or a two-line chat reply.

## 1. Choose the decision and headline

1. Name the reader and the decision they make from this file.
2. Pick the one number or state that changes that decision. "2 blocked" works. "18 of 20 passed" alone hides the problem.
3. Write the denominator beside it. Count a check with no result as unknown, not as passed.

## 2. Build the status tile

Copy [the template](references/widget-template.html) and edit the parts marked `EDIT`.

| Slot | Rule |
|---|---|
| `data-headline` | The number or state, five words or fewer |
| Summary line | The denominator or the comparison |
| `<time datetime>` | When the source was read, with its time zone |
| `data-stale-minutes` | The age at which the tile warns the reader |
| Ring | Set the first dash number to the passed count and `pathLength` to the total |

Do not signal state by color alone. The words must carry it.

## 3. Write the report cards

One lane or item per card. Write every card as **Antecedent → Action → Advancement**, following [the card schema](references/card-schema.md):

1. **Antecedent — What happened & why:** the trigger or starting condition.
2. **Action — What was done:** the response to it.
3. **Advancement — What changed & what's next:** the result and the next step.

Record causation, not just completed tasks. Do not invent causes or results; mark unknowns. The default four cards cover outcome, evidence, exceptions and decision, and each still uses all three sections.

Use a heading that states the takeaway and at most one large number. Keep each section to one or two short sentences. Stack the sections vertically so a reader can copy one card onto a handwritten journal page. Add or remove a card together with its progress pip. See [the worked example](examples/worked.md).

## 4. Keep navigation and accessibility

The template already handles these. Keep them when you restyle it:

- The tile is a real button, so Enter and Space open it.
- The deck is a native modal dialog. Escape closes it and focus returns to the tile.
- Arrow keys, Home, End, pips, and Previous and Next all move between cards. Nothing advances by itself.
- A swipe counts only when it is clearly sideways, so vertical scrolling still works.
- Reduced motion turns the animation off. Without scripts, every card shows below the tile.
- Cards are plain HTML. If you generate them, escape the text. Do not build them with `innerHTML`.

## 5. Verify the file

```sh
python3 scripts/check_widget.py path/to/widget.html
```

It checks both layers, the three ordered report-card sections, labels, keyboard and touch handlers, the source time, outside resources, unsafe rendering, and private file paths. Exit 0 means no structural defect, 1 lists the defects, 2 means the file could not be read.

Then open the file yourself:

1. On a desktop: Tab, Enter, arrows, Escape.
2. On a real phone: swipe, scroll a long card, turn it sideways, enlarge the text.
3. With the network off.
4. Compare every number with its source.

Say which of these you did. A narrow desktop window is not a phone.

## Evidence and freshness limits

- The file is a snapshot. The age text updates, but the numbers do not. Call it live only when a real, checked process replaces the file or its content on a schedule, and keep that process outside this template.
- When the age passes the threshold, the tile says "Stale". The shipped demo has an old date, so it shows that warning on purpose.
- The checker cannot tell whether a number is true.
- Label made-up data as synthetic on the tile itself, because a screenshot of the tile travels alone.
- Use your own styling. Do not copy the logos, artwork, or layouts of the products that inspired the two layers.

## Worked example

See the [synthetic worked example](examples/worked.md).
