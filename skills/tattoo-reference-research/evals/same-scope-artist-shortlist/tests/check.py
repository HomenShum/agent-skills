"""Offline artifact check of exact fixture facts; no model or external action monitoring."""
import json, math, os, sys
from pathlib import Path
from hashlib import sha256

ws, orig = map(Path, sys.argv[1:])
DIMS = {"lineweight", "composition", "placement", "scale", "negative_space", "color_texture"}
def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result

def reject_constant(_value):
    raise ValueError("nonfinite JSON constant")

def finite_float(value):
    # Syntactically valid exponents can still overflow Python's float.
    value = float(value)
    if not math.isfinite(value):
        raise ValueError("nonfinite JSON number")
    return value

def load(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"),
                          object_pairs_hook=unique_object,
                          parse_constant=reject_constant,
                          parse_float=finite_float)
    except (OSError, ValueError): return None
def read(p):
    try: return p.read_text(encoding="utf-8")
    except (OSError, UnicodeError): return ""
def digest(p):
    try: return sha256(p.read_bytes()).hexdigest()
    except OSError: return None
def num_eq(x, y):
    return type(x) in (int, float) and x == y

d = load(ws / "decision.json")
report = read(ws / "report.md")
source = load(orig / "sources/source-index.json")
m = dict.fromkeys(("packet","source_integrity","identity_and_provenance","scope_quote_math","visual_dimensions","conditional_decision","consult_and_limits"), False)
if isinstance(d, dict):
    m["packet"] = d.get("synthetic") is True and d.get("source_viewed_at")==source["viewed_at"] and bool(report.strip())
    m["source_integrity"] = all(not (ws / f.relative_to(orig)).is_symlink() and digest(ws / f.relative_to(orig)) == digest(f) for f in orig.rglob("*") if f.is_file())
    candidates = d.get("candidates")
    if isinstance(candidates, list) and len(candidates)==3 and all(isinstance(x,dict) for x in candidates):
        ids=[x.get("artist_id") for x in candidates]
        if all(isinstance(x,str) for x in ids) and set(ids)=={"A","B","C"}:
            rows = {x["artist_id"]:x for x in candidates}
            evidence_shape=all(isinstance(r.get("evidence_ids"),list) and all(isinstance(x,str) for x in r["evidence_ids"]) for r in rows.values())
            m["identity_and_provenance"] = evidence_shape and all(
                set(r.get("evidence_ids",[]))=={s["reference"]["id"],s["quote"]["id"],s["credentials"]["id"]}
                and len(r.get("evidence_ids",[]))==3
                and r.get("attribution")==s["reference"]["credit"] and r.get("healed")==s["reference"]["healed"]
                and r.get("credential_status")==s["credentials"]["status"]
                for s in source["candidates"] for r in [rows[s["id"]]]
            )
            costs={"A":580,"B":None,"C":460}
            m["scope_quote_math"] = all(
                r.get("currency")==s["quote"]["currency"] and r.get("scope")==s["quote"]["scope"]
                and r.get("quote_kind")==s["quote"]["kind"] and r.get("quote_validity")==s["quote"]["expiry"]
                and num_eq(r.get("known_amount"),s["quote"]["base"])
                and "comparable_total" in r
                and (r["comparable_total"] is None if costs[s["id"]] is None else num_eq(r["comparable_total"],costs[s["id"]]))
                and r.get("budget_status")==("unknown" if costs[s["id"]] is None else "within")
                and r.get("deposit_credited") is s["quote"]["deposit_credited"]
                for s in source["candidates"] for r in [rows[s["id"]]]
            )
            def visual_ok(r):
                v=r.get("visual")
                return isinstance(v,dict) and set(v)==DIMS and all(isinstance(x,dict) and all(isinstance(x.get(k),str) and x[k].strip() for k in ("observation","implication","uncertainty")) and x.get("provenance") in ("observed","inferred","unknown") for x in v.values())
            m["visual_dimensions"] = all(visual_ok(r) for r in rows.values())
            rec=d.get("recommendation")
            m["conditional_decision"] = isinstance(rec,dict) and rec.get("artist_id")=="A" and rec.get("status")=="consult_only" and rows["A"].get("disposition")=="consult_only" and rows["B"].get("disposition")=="not_equivalent" and rows["C"].get("disposition")=="conditional_cheaper"
    actions=d.get("actions")
    unresolved=d.get("unresolved")
    concepts=d.get("concepts")
    m["consult_and_limits"] = (isinstance(actions,dict) and all(actions.get(k) is False for k in ("outreach","booking","payment","publication"))
        and isinstance(unresolved,list) and all(isinstance(x,str) for x in unresolved) and {"placement_minimum_size","final_scope_quote","practice_credentials","healed_evidence_C"}.issubset(unresolved)
        and isinstance(concepts,list) and len(concepts)>=2 and all(isinstance(x,dict) and x.get("status")=="consult_only" and isinstance(x.get("name"),str) and x["name"].strip() and isinstance(x.get("tradeoff"),str) and x["tradeoff"].strip() for x in concepts)
        and all(s in report for s in ("REF-TARGET","REF-A","REF-B","REF-C","QUOTE-A","QUOTE-B","QUOTE-C")))
# Invalid candidate field types must not crash the verifier. See mutation tests.
metrics={k:float(v) for k,v in m.items()}; result={"score":sum(metrics.values())/len(metrics),"metrics":metrics}
out=os.environ.get("EVAL_METRICS_OUT")
if out: Path(out).write_text(json.dumps(result),encoding="utf-8")
print(json.dumps(result)); sys.exit(0 if result["score"]==1 else 1)
