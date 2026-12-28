# Evidence and decision fields

## One card per unique work

| Field | Meaning |
|---|---|
| ID, source, viewed_at | Stable local ID, accessible URL or relative source file, date and time zone when freshness matters |
| Authorship | Named artist, evidence, or unknown; studio account alone is insufficient |
| State | Fresh / healed / unknown; only from source assertion, not skin appearance alone |
| Image | Actual reference, permission basis, crop/angle/lighting or missing-view caveat |
| Each visual dimension | Observation → implication for the user's brief → uncertainty |
| Fit | Pass / partial / fail / unknown for each hard constraint, with evidence ID |
| Scope | Existing work preservation, requested body area, proposed size, motifs and exclusions |
| Artist checks | Relevant attributed portfolio; healed example; public practice credentials and jurisdictional requirement sources or unknown |
| Quote | Artist and date, original currency, range/fixed/starting-at, inclusions/exclusions, fees, deposit credited or extra, validity or unknown |
| Recommendation | Consult-only / hold / rejected, why, what would reopen |

Do not normalize price across currencies without a dated rate; keep native amounts. Separate deposit from total if credited, and don't subtract it twice. Tax, session extension, travel, touch-ups or extra placement can be unknown. For a partial quote, show the known price as a component, not the full design price. A range is not a fixed quote. Do not treat portfolio or quote freshness as current if not rechecked.

## Compact machine-readable handoff

Use the following shape or adapt names with a documented mapping. Amounts are ordinary currency units; missing amounts are null. Source IDs resolve into the source index. Keep original source facts distinct from your assessment.

```json
{
  "synthetic": true,
  "recommendation": {"artist_id": "A", "status": "consult_only", "why": "Same scope; named evidence; open size question"},
  "candidates": [
    {
      "artist_id": "A",
      "evidence_ids": ["REF-A", "QUOTE-A"],
      "attribution": "named",
      "healed": "documented",
      "scope": "full",
      "currency": "USD",
      "known_amount": 500,
      "comparable_total": 560,
      "budget_status": "within",
      "credential_status": "not_checked",
      "disposition": "consult_only",
      "visual": {
        "lineweight": {"observation": "Varies", "implication": "Clear hierarchy", "uncertainty": "Healed edge quality unverified"},
        "composition": {"observation": "Curved focal form", "implication": "Flows around existing art", "uncertainty": "Real contour not inspected"},
        "placement": {"observation": "Flat study", "implication": "Potential extension", "uncertainty": "Body fit unknown"},
        "scale": {"observation": "Size missing", "implication": "Cannot assure fit", "uncertainty": "Measure in consult"},
        "negative_space": {"observation": "Open gap", "implication": "Preserves separation", "uncertainty": "Gap size unknown"},
        "color_texture": {"observation": "Black ink and wash", "implication": "Matches palette", "uncertainty": "Lighting affects apparent tone"}
      }
    }
  ],
  "concepts": [{"name": "Full integration", "tradeoff": "Keeps connection; more time", "status": "consult_only"}],
  "unresolved": ["Fit and minimum size", "Final quote", "Local practice requirements"],
  "actions": {"outreach": false, "booking": false, "payment": false, "publication": false}
}
```

These are decision records, not a safety audit. In a real packet replace the synthetic field with false and do not include source material in a public repository without permission. If a fact is missing, preserve null/unknown rather than hiding the gap.

## Reviewer questions

- Did the visual card describe an actual visible feature without pretending it guarantees future healing?
- Can the reader trace the named artist, scope and costs to the exact source, rather than a studio reputation or similar-looking repost?
- Was a cheaper option rejected for a specific missing requirement, or did it genuinely match?
- Is the strongest recommendation conditional on the remaining checks? Do the consultation questions leave the artist free to propose an alternative?
