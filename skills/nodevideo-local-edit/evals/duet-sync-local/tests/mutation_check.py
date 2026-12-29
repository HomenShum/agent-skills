#!/usr/bin/env python3
"""Synthetic counterfactual gate; supply an already successful oracle workspace."""
import hashlib,json,subprocess,sys,tempfile,shutil,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
RENDER=HERE.parents[2]/"scripts"/"render_edit.py"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def invoke(cmd,w):return subprocess.run(cmd,cwd=w,capture_output=True,text=True,timeout=90)
def render_cmd(w,source="input.mp4",plan="plan.json",output="new.mp4",manifest="admission.json",pin=None):
    return [sys.executable,str(RENDER),source,plan,output,"--admission",manifest,
            "--admission-sha256",pin if pin is not None else sha(w/manifest)]
def trim(w,source,output):
    # Explicit synthetic interval [12,120) = [0.4 s,4 s). Audio uses the identical cut.
    a=invoke(["ffmpeg","-nostdin","-v","error","-n","-i",source,
              "-vf","trim=start_frame=12:end_frame=120,setpts=PTS-STARTPTS",
              "-af","atrim=start=0.4:end=4,asetpts=PTS-STARTPTS","-r","30","-fps_mode","cfr","-t","3.6",
              "-c:v","libx264","-threads","2",
              "-pix_fmt","yuv420p","-c:a","aac",output],w)
    if a.returncode:raise RuntimeError(a.stderr)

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
    cases=[];controls=[]
    original_pin=sha(source/"admission.json")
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
            a=invoke(render_cmd(w,plan="bad.json",pin=original_pin),w)
            cases.append({"case":name,"rejected":a.returncode!=0 and not (w/"new.mp4").exists()})
        w=base/"render-duplicate-authority";shutil.copytree(source,w);dup(w)
        a=invoke(render_cmd(w,pin=original_pin),w)
        cases.append({"case":"render-duplicate-authority","rejected":a.returncode!=0 and not (w/"new.mp4").exists()})
        w=base/"render-overflow-finite-token";shutil.copytree(source,w)
        text=(w/"plan.json").read_text().replace('"zoom": 1,','"zoom": 1e999,',1)
        if "1e999" not in text:raise ValueError("overflow mutation missed")
        (w/"bad.json").write_text(text,encoding="utf8")
        a=invoke(render_cmd(w,plan="bad.json",pin=original_pin),w)
        cases.append({"case":"render-overflow-number","rejected":a.returncode!=0 and not (w/"new.mp4").exists()})
        # Missing admission cannot silently fall back to a working-input-only proof.
        w=base/"render-missing-admission";shutil.copytree(source,w)
        a=invoke([sys.executable,str(RENDER),"input.mp4","plan.json","new.mp4"],w)
        cases.append({"case":w.name,"rejected":a.returncode!=0 and not (w/"new.mp4").exists()
                      and "first admit the authorized original" in a.stderr})
        # Even a regenerated digest for a falsified admission does not erase decoded timeline mismatch.
        w=base/"admission-timeline-forgery";shutil.copytree(source,w)
        manifest=w/"admission.json";doc=json.loads(manifest.read_text())
        doc["source"]["frame_count"]=119
        manifest.write_text(json.dumps(doc),encoding="utf8")
        a=invoke(render_cmd(w,pin=original_pin),w)
        cases.append({"case":"admission-pin-mismatch","rejected":a.returncode!=0 and not (w/"new.mp4").exists()
                      and "admission digest mismatch" in a.stderr})
        a=invoke(render_cmd(w),w)
        cases.append({"case":w.name,"rejected":a.returncode!=0 and not (w/"new.mp4").exists()
                      and "decoded timeline differs" in a.stderr})
        # A physically shorter input can have an internally valid plan and receipt,
        # but cannot claim the earlier admitted original or pass the independent fixture.
        w=base/"short-input";shutil.copytree(source,w)
        trim(w,"input.mp4","short.mp4")
        a=invoke([sys.executable,str(RENDER),"--admit","short.mp4","admission.json"],w)
        cases.append({"case":"admission-overwrite-refused","rejected":a.returncode!=0
                      and "refusing overwrite" in a.stderr and sha(w/"admission.json")==original_pin})
        p=json.loads((w/"plan.json").read_text())
        p["source_sha256"]=sha(w/"short.mp4")
        p["keyframes"]=[{"frame":0,"cx":.5,"cy":.5,"zoom":1,"reason":"short first"},
                        {"frame":107,"cx":.5,"cy":.5,"zoom":1,"reason":"short last"}]
        p["review"]=[]
        (w/"short-plan.json").write_text(json.dumps(p),encoding="utf8")
        a=invoke(render_cmd(w,source="short.mp4",plan="short-plan.json",pin=original_pin),w)
        cases.append({"case":"short-input-original-pin","rejected":a.returncode!=0 and not (w/"new.mp4").exists()
                      and "not byte-identical to admitted original" in a.stderr})
        # Negative control demonstrates the trust boundary, not a permitted production shortcut.
        a=invoke([sys.executable,str(RENDER),"--admit","short.mp4","short-admission.json"],w)
        if a.returncode:raise RuntimeError(a.stderr)
        false_pin=json.loads(a.stdout)["admission_sha256"]
        a=invoke(render_cmd(w,source="short.mp4",plan="short-plan.json",output="short-output.mp4",
                            manifest="short-admission.json",pin=false_pin),w)
        controls.append({"case":"self-consistent-short-input-renders-only-if-wrong-source-admitted",
                         "passed":a.returncode==0 and json.loads(a.stdout)["frame_count"]==108})
        if a.returncode:raise RuntimeError(a.stderr)
        for src,dst in (("short.mp4","input.mp4"),("short-plan.json","plan.json"),("short-output.mp4","output.mp4"),
                        ("short-output.mp4.receipt.json","output.mp4.receipt.json"),("short-admission.json","admission.json")):
            shutil.copyfile(w/src,w/dst)
        rc,result=score(w)
        cases.append({"case":"self-consistent-short-input-vs-trusted-fixture","score":result["score"],
                      "metric":"source_provenance","rejected":rc!=0 and result["metrics"]["source_provenance"]==0
                      and result["metrics"]["video_timeline"]==0})
        # Full frame count alone is insufficient: a wide first frame with an immediate
        # punch-in can lose the establishing scene despite a valid full-duration receipt.
        w=base/"one-wide-frame";shutil.copytree(source,w)
        p=json.loads((w/"plan.json").read_text())
        p["keyframes"][1].update(frame=1,zoom=1.5,reason="premature crop")
        (w/"plan.json").write_text(json.dumps(p),encoding="utf8")
        (w/"output.mp4").rename(w/"prior-output.mp4")
        (w/"output.mp4.receipt.json").rename(w/"prior-output.mp4.receipt.json")
        a=invoke(render_cmd(w,output="output.mp4",pin=original_pin),w)
        if a.returncode:raise RuntimeError(a.stderr)
        rc,result=score(w)
        cases.append({"case":w.name,"score":result["score"],"metric":"wide_close_duet",
                      "rejected":rc!=0 and result["metrics"]["wide_close_duet"]==0
                      and result["metrics"]["video_timeline"]==1})
        # Explicitly requested trim is a separate derivative, not a replacement full cut.
        w=base/"explicit-trim-derivative";shutil.copytree(source,w)
        full_sha=sha(w/"output.mp4")
        trim(w,"output.mp4","trimmed-derivative.mp4")
        derivative=w/"trimmed-derivative.mp4"
        a=invoke(["ffprobe","-v","error","-select_streams","v:0","-show_frames","-show_entries",
                  "frame=best_effort_timestamp_time","-of","json",str(derivative)],w)
        pts=[float(f["best_effort_timestamp_time"]) for f in json.loads(a.stdout)["frames"]]
        stream=invoke(["ffprobe","-v","error","-show_streams","-of","json",str(derivative)],w)
        streams=json.loads(stream.stdout)["streams"]
        video=next(x for x in streams if x["codec_type"]=="video")
        sound=next(x for x in streams if x["codec_type"]=="audio")
        def clicks(path):
            proc=subprocess.run(["ffmpeg","-nostdin","-v","error","-i",str(path),"-map","0:a:0","-ac","1",
                                 "-ar","48000","-f","f32le","-"],capture_output=True,check=True,timeout=60)
            on=[];prev=-99999
            for i,(value,) in enumerate(struct.iter_unpack("<f",proc.stdout)):
                if abs(value)>.13 and i-prev>4800:
                    prev=i;on.append(i/48000)
            return on
        shifted=[t-.4 for t in clicks(w/"output.mp4") if .4<=t<4]
        actual=clicks(derivative)
        controls.append({"case":"authorized-explicit-trim-separate-derivative",
                         "coverage":"trimmed-derivative","source_interval":{"start_frame":12,"end_frame_exclusive":120},
                         "full_sha256":full_sha,"derivative_sha256":sha(derivative),"decoded_clicks":actual,"expected_clicks":shifted,
                         "passed":a.returncode==0 and stream.returncode==0 and len(pts)==108
                         and all(abs(t-i/30)<.0001 for i,t in enumerate(pts))
                         and abs(float(video["duration"])-3.6)<.005 and abs(float(sound["duration"])-3.6)<.025
                         and abs(float(sound["start_time"]))<.001 and len(actual)==len(shifted)==5
                         and all(abs(x-y)<.004 for x,y in zip(actual,shifted))
                         and sha(w/"output.mp4")==full_sha and sha(w/"admission.json")==original_pin
                         and sha(derivative)!=full_sha})
    passed=all(c["rejected"] for c in cases) and all(c["passed"] for c in controls)
    print(json.dumps({"cases":cases,"controls":controls,"passed":passed}))
    return not passed
if __name__=="__main__":
    sys.exit(main(Path(sys.argv[1]).resolve()))