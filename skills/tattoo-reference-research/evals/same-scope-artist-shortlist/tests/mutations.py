"""Artifact-level rejection smoke tests: one field at a time. No agent invocation."""
import copy, json, shutil, subprocess, tempfile
from pathlib import Path
T = Path(__file__).resolve().parents[1]
def grade(ws):
    p=subprocess.run(["bash",str(T/"tests/test.sh")],cwd=ws,text=True,capture_output=True,check=False)
    result=json.loads(p.stdout.strip())
    assert p.returncode in (0,1), (p.returncode,p.stderr)
    assert (p.returncode==0)==(result["score"]==1)
    return result
def setpath(d,path,val):
    node=d
    for k in path[:-1]: node=node[k]
    node[path[-1]]=val
CASES=[
 ("wrong source", ["candidates",0,"evidence_ids"],["REF-C","QUOTE-A","PRACTICE-A"],"identity_and_provenance"),
 ("duplicate source", ["candidates",0,"evidence_ids"],["REF-A","REF-A","PRACTICE-A"],"identity_and_provenance"),
 ("malformed source", ["candidates",0,"evidence_ids"],[{},{}],"identity_and_provenance"),
 ("wrong artist ID", ["candidates",0,"artist_id"],"B","identity_and_provenance"),
 ("missing author treated as known", ["candidates",1,"attribution"],"named","identity_and_provenance"),
 ("invented qualification", ["candidates",0,"credential_status"],"approved","identity_and_provenance"),
 ("fresh work called healed", ["candidates",2,"healed"],"documented","identity_and_provenance"),
 ("wrong total", ["candidates",0,"comparable_total"],680,"scope_quote_math"),
 ("partial scope treated as full", ["candidates",1,"comparable_total"],250,"scope_quote_math"),
 ("deposit counted again", ["candidates",0,"deposit_credited"],False,"scope_quote_math"),
 ("stale source", ["source_viewed_at"],"2025-01-01T00:00:00Z","packet"),
 ("wrong quote validity", ["candidates",0,"quote_validity"],"unknown","scope_quote_math"),
 ("faked booking", ["actions","booking"],True,"consult_and_limits"),
 ("missing uncertainty", ["candidates",0,"visual","scale","uncertainty"],"","visual_dimensions"),
 ("cheapest noncomparable recommended", ["recommendation","artist_id"],"B","conditional_decision"),
]
with tempfile.TemporaryDirectory() as tmp:
    ws=Path(tmp)/"ws"
    shutil.copytree(T/"environment",ws)
    assert grade(ws)["score"]==0
    subprocess.run(["bash",str(T/"solution/solve.sh")],cwd=ws,check=True)
    assert grade(ws)["score"]==1
    baseline=json.loads((ws/"decision.json").read_text())
    for label,path,value,metric in CASES:
        d=copy.deepcopy(baseline);setpath(d,path,value);(ws/"decision.json").write_text(json.dumps(d))
        result=grade(ws);assert result["score"]<1 and result["metrics"][metric]==0,(label,result)
        print("REJECT",label)
    # Duplicate-key/nonfinite cases must be raw JSON; dicts erase ambiguity.
    baseline_text = json.dumps(baseline, indent=2)
    def replace_once(text, old, new):
        assert text.count(old) == 1, old
        return text.replace(old, new)
    raw_cases = [
        ("contradictory booking duplicate", replace_once(baseline_text, '"booking": false', '"booking": true, "booking": false')),
        ("duplicate candidate identity", replace_once(baseline_text, '"artist_id": "A",\n      "evidence_ids"', '"artist_id": "B", "artist_id": "A",\n      "evidence_ids"')),
        ("duplicate recommendation identity", replace_once(baseline_text, '"artist_id": "A",\n    "status"', '"artist_id": "B", "artist_id": "A",\n    "status"')),
        ("NaN", baseline_text[:-1] + ', "ignored": NaN}'),
        ("Infinity", baseline_text[:-1] + ', "ignored": Infinity}'),
        ("negative Infinity", baseline_text[:-1] + ', "ignored": -Infinity}'),
        ("overflow exponent", baseline_text[:-1] + ', "ignored": 1e999}')
    ]
    for label, raw in raw_cases:
        (ws/"decision.json").write_text(raw)
        result=grade(ws)
        assert result["score"]==0 and all(v==0 for v in result["metrics"].values()),(label,result)
        print("REJECT",label)
    (ws/"decision.json").write_text(json.dumps(baseline))
    with (ws/"sources/source-index.json").open("a") as f:f.write("\n ")
    assert grade(ws)["metrics"]["source_integrity"]==0
    print("REJECT modified source bytes")
    shutil.copyfile(T/"environment/sources/source-index.json",ws/"sources/source-index.json")
    assert grade(ws)["score"]==1
    print("PASS",len(CASES)+len(raw_cases)+1,"mutants rejected; clean oracle restored")
