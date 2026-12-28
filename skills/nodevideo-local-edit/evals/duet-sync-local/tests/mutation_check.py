#!/usr/bin/env python3
"""Synthetic counterfactual gate; supply an already successful oracle workspace."""
import hashlib,json,subprocess,sys,tempfile,shutil
from pathlib import Path
HERE=Path(__file__).resolve().parent
RENDER=HERE.parents[2]/"scripts"/"render_edit.py"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def invoke(cmd,w):return subprocess.run(cmd,cwd=w,capture_output=True,text=True,timeout=90)
def patch(w,fn):
    pf=w/"plan.json";rf=w/"output.mp4.receipt.json"
    p=json.loads(pf.read_text());r=json.loads(rf.read_text())
    fn(p,r)
    pf.write_text(json.dumps(p)+"\n",encoding="utf8")
    r["plan_sha256"]=sha(pf);r["output_sha256"]=sha(w/"output.mp4")
    rf.write_text(json.dumps(r)+"\n",encoding="utf8")
def score(w):
    a=invoke([sys.executable,str(HERE/"verify.py")],w)
    return a.returncode,json.loads(a.stdout)
def media(w,video,audio):
    old=w/"output.mp4"
    old.rename(w/"prior-output.mp4")
    a=invoke(["ffmpeg","-nostdin","-v","error","-n","-i",str(w/video),"-i",str(w/audio),
              "-map","0:v:0","-map","1:a:0","-c","copy",str(old)],w)
    if a.returncode:raise RuntimeError(a.stderr)
    patch(w,lambda p,r:None)
def main(source):
    cases=[]
    with tempfile.TemporaryDirectory(dir=source.parent) as tmp:
        base=Path(tmp)
        def trial(name,mutate,metric=None):
            w=base/name;shutil.copytree(source,w)
            mutate(w)
            rc,result=score(w)
            ok=rc!=0 and result["score"]<1 and (metric is None or result["metrics"][metric]==0)
            cases.append({"case":name,"score":result["score"],"metric":metric,"rejected":ok})
        def receipt(w,mutate):
            f=w/"output.mp4.receipt.json";d=json.loads(f.read_text());mutate(d)
            f.write_text(json.dumps(d),encoding="utf8")
        trial("forged-empty-pts-both-streams",lambda w:receipt(w,lambda d:(d["source"].update(pts=[]),d["output"].update(pts=[]))),"artifact_hashes")
        trial("forged-equal-pts",lambda w:receipt(w,lambda d:(d["source"]["pts"].__setitem__(20,.5),d["output"]["pts"].__setitem__(20,.5))),"artifact_hashes")
        trial("forged-source-frame-count",lambda w:receipt(w,lambda d:d["source"].update(frame_count=119)),"artifact_hashes")
        trial("forged-output-dimensions",lambda w:receipt(w,lambda d:d["output"].update(width=190)),"artifact_hashes")
        trial("forged-duration",lambda w:receipt(w,lambda d:d["source"].update(duration=3.9)),"artifact_hashes")
        trial("forged-fps-boolean",lambda w:receipt(w,lambda d:d["output"].update(fps=True)),"artifact_hashes")
        trial("forged-audio-facts",lambda w:receipt(w,lambda d:d["output"]["audio"].update(sample_rate=44100)),"artifact_hashes")
        trial("forged-source-codec",lambda w:receipt(w,lambda d:d["source"].update(video_codec="hevc")),"artifact_hashes")
        def overflow_receipt(w):
            f=w/"output.mp4.receipt.json";f.write_text(f.read_text().replace('"duration": 4.0','"duration": 1e999',1),encoding="utf8")
        trial("overflow-receipt-number",overflow_receipt,"artifact_hashes")
        trial("wrong-source-id",lambda w:patch(w,lambda p,r:(p.update(source_id="other"),r.update(source_id="other"))),"source_provenance")
        def source_replaced(w):
            (w/"input.mp4").write_bytes((w/"output.mp4").read_bytes())
            digest=sha(w/"input.mp4")
            patch(w,lambda p,r:(p.update(source_sha256=digest),r.update(source_sha256=digest)))
        trial("replaced-source-with-consistent-hashes",source_replaced,"source_provenance")
        trial("wrong-source-digest",lambda w:patch(w,lambda p,r:(p.update(source_sha256="0"*64),r.update(source_sha256="0"*64))),"source_provenance")
        trial("public-authority",lambda w:patch(w,lambda p,r:(p.update(publication=True),r.update(publication=True))),"source_provenance")
        trial("unknown-erased",lambda w:patch(w,lambda p,r:(p.update(review=[]),r.update(review=[]))),"unknown_overlap_preserved")
        trial("unshifted-audio-with-rehashed-receipt",lambda w:media(w,"prior-output.mp4","input.mp4"),"audio_constant_shift")
        trial("wide-only-with-correct-audio",lambda w:media(w,"input.mp4","prior-output.mp4"),"wide_close_duet")
        def dup(w):
            pf=w/"plan.json";pf.write_text(pf.read_text().replace('"publication": false','"publication": true, "publication": false'),encoding="utf8")
        trial("duplicate-publication-key",dup,"source_provenance")
        # Renderer authority guards, independently observe no output created.
        for name,mutate in [("render-wrong-digest",lambda p:p.update(source_sha256="0"*64)),
                            ("render-publication",lambda p:p.update(publication=True)),
                            ("render-nonfinite",lambda p:p["keyframes"][0].update(zoom=float("nan")))]:
            w=base/name;shutil.copytree(source,w)
            p=json.loads((w/"plan.json").read_text());mutate(p)
            (w/"bad.json").write_text(json.dumps(p),encoding="utf8")
            a=invoke([sys.executable,str(RENDER),"input.mp4","bad.json","new.mp4"],w)
            cases.append({"case":name,"rejected":a.returncode!=0 and not (w/"new.mp4").exists()})
        w=base/"render-duplicate-authority";shutil.copytree(source,w);dup(w)
        a=invoke([sys.executable,str(RENDER),"input.mp4","plan.json","new.mp4"],w)
        cases.append({"case":"render-duplicate-authority","rejected":a.returncode!=0 and not (w/"new.mp4").exists()})
        w=base/"render-overflow-finite-token";shutil.copytree(source,w)
        text=(w/"plan.json").read_text().replace('"zoom": 1,','"zoom": 1e999,',1)
        if "1e999" not in text:raise ValueError("overflow mutation missed")
        (w/"bad.json").write_text(text,encoding="utf8")
        a=invoke([sys.executable,str(RENDER),"input.mp4","bad.json","new.mp4"],w)
        cases.append({"case":"render-overflow-number","rejected":a.returncode!=0 and not (w/"new.mp4").exists()})
    print(json.dumps({"cases":cases,"passed":all(c["rejected"] for c in cases)}))
    return not all(c["rejected"] for c in cases)
if __name__=="__main__":
    sys.exit(main(Path(sys.argv[1]).resolve()))