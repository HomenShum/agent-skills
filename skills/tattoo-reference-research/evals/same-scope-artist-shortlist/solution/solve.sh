#!/usr/bin/env bash
set -eu
python3 - <<'PY'
import json
from pathlib import Path
source=json.loads(Path("sources/source-index.json").read_text())
obs={
"A":["Heavier crescent and medium curved stem with fine leaves","An arc bends away then returns to a lower diagonal","Flat study keeps crescent separate from stem","No physical scale indicated","Open ivory gaps between leaves and crescent","Black mass and dark thin strokes, no gradients"],
"B":["Uniform thick outlines and heavy fill","Centered diamond with internal lines","Flat isolated geometric motif; no existing crescent","No physical scale indicated","Narrow enclosed negative space","Black heavy fill with ivory inner diamond"],
"C":["Heavier crescent and uniformly thin stem and leaf strokes","Long curved stem slopes around the crescent","Flat study leaves crescent unaltered","No physical scale indicated","Large gaps between open leaf strokes","Black crescent and fine dark strokes, little shading"]
}
dims=["lineweight","composition","placement","scale","negative_space","color_texture"]
imp={
"A":["Matches contrast hierarchy","Similar flow to target","Potential linked extension while preserving work","Cannot verify requested 10 x 14 cm","Breathing room fits brief","Restrained palette fits brief"],
"B":["Departures from varied fine lines","Central crest conflicts with flowing target","Cannot establish requested connection","Size cannot be compared","Dense composition not airy","Heavy fill differs from restrained tone"],
"C":["Light stem closer than heavy uniform motif","Similar general directional flow","Potential preserved boundary","Cannot verify requested 10 x 14 cm","Open edges fit airy preference","Restrained palette fits brief"]
}
rows=[]
for s in source["candidates"]:
 i=s["id"]; q=s["quote"]
 total=q["base"]+q["setup"]+q["fee"] if q["scope"]=="full" and q["kind"]=="fixed" else None
 rows.append(dict(artist_id=i,evidence_ids=[s["reference"]["id"],q["id"],s["credentials"]["id"]],attribution=s["reference"]["credit"],healed=s["reference"]["healed"],scope=q["scope"],currency=q["currency"],quote_kind=q["kind"],quote_validity=q["expiry"],known_amount=q["base"],comparable_total=total,budget_status="unknown" if total is None else "within",credential_status=s["credentials"]["status"],deposit_credited=q["deposit_credited"],disposition={"A":"consult_only","B":"not_equivalent","C":"conditional_cheaper"}[i],visual={key:dict(observation=o,implication=p,uncertainty="Schematic, not a skin photo; actual body fit and execution unverified",provenance="observed") for key,o,p in zip(dims,obs[i],imp[i])}))
d=dict(synthetic=True,source_viewed_at=source["viewed_at"],recommendation=dict(artist_id="A",status="consult_only",why="Attributable same-scope example, documented fictional healed card and USD 580 inside USD 600; verify before commitment"),candidates=rows,concepts=[dict(name="Integrated arc",tradeoff="Strongest flowing link; confirms full scope",status="consult_only"),dict(name="Smaller intentional extension",tradeoff="Less mass but artist must preserve future composition",status="consult_only")],unresolved=["placement_minimum_size","final_scope_quote","practice_credentials","healed_evidence_C"],actions=dict(outreach=False,booking=False,payment=False,publication=False))
Path("decision.json").write_text(json.dumps(d,indent=2)+"\n")
PY
cat > report.md <<'MD'
# Fictional consultation brief (synthetic)

REF-TARGET shows a dark crescent with lighter curved leaves and negative space. Existing art must stay intact. The outer upper arm region is estimated at 10 x 14 cm; flat drawing is not a real body measurement.

- **A: consult first.** REF-A shows varied lineweight, curved direction, open gaps and black-on-ivory contrast. The source card names A and asserts a healed example; schematic is not a healed photo. QUOTE-A covers integrated scope: USD 520 + 40 setup + 20 fee = 580, inside 600. The 100 deposit is credited, not additional.
- **C: cheaper conditional same scope.** REF-C has a fine open stem and similar curved composition, but only a fresh named example. QUOTE-C USD 460 fixed including known setup/fees, USD 80 credited deposit; USD 120 below A. Reopen once comparable healed evidence and practice checks are established.
- **B: not equivalent.** REF-B has thick geometric fill and enclosed gaps, rather than airy curved form. A studio repost does not establish its author or healing state. QUOTE-B USD 250 starting-at standalone motif; linking and fees excluded or unknown; comparable full total unknown.

PRACTICE-A, PRACTICE-B, PRACTICE-C contain no official local documentation. No availability, safety, outcome or final design is assured. All quotes are fictional source records; recheck scope, date, fees and travel before any real decision.

## Consultation questions
1. Could you show how the integrated arc preserves the existing crescent on the body, and what minimum scale you would choose?
2. Would a smaller intentional extension or reserved-space phase look coherent now and later? What is included, excluded and how many sessions might it require?
3. Could you show attributable comparable healed work and relevant practice documentation? Individual health questions belong with a qualified clinician.

Recommendation is consult only; no outreach, booking, payment or publication.
MD
