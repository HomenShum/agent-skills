#!/usr/bin/env python3
"""Independent actual decoded video/audio grader. No renderer imports."""
import hashlib,json,os,struct,subprocess,sys,math,tempfile
from pathlib import Path
W,H,N=192,108,120
METRICS=("source_provenance","artifact_hashes","video_timeline","audio_constant_shift","wide_close_duet",
         "unknown_overlap_preserved","restrained_grade","honest_handoff")
ROOT=Path.cwd()
TASK=Path(__file__).resolve().parents[1]
def strict_json(text):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:
                raise ValueError("duplicate JSON key: "+k)
            result[k]=v
        return result
    def constant(s):
        raise ValueError("nonfinite JSON constant: "+s)
    def number(s):
        v=float(s)
        if not math.isfinite(v):
            raise ValueError("nonfinite JSON number: "+s)
        return v
    def integer_value(s):
        v=int(s)
        if abs(v)>2**53-1:
            raise ValueError("JSON integer outside exact interoperable range")
        return v
    return json.loads(text,object_pairs_hook=pairs,parse_constant=constant,parse_float=number,parse_int=integer_value)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(args):return subprocess.run(args,check=True,capture_output=True,timeout=60).stdout
def probe(p):
    s=json.loads(run(["ffprobe","-v","error","-show_streams","-of","json",str(p)]))["streams"]
    frames=json.loads(run(["ffprobe","-v","error","-select_streams","v:0","-show_frames",
                           "-show_entries","frame=best_effort_timestamp_time","-of","json",str(p)]))["frames"]
    return s,[float(f["best_effort_timestamp_time"]) for f in frames]
def same_integer(value,expected):
    return type(value) is int and value==expected
def same_number(value,expected,tolerance=.000001):
    return type(value) in (int,float) and math.isfinite(value) and abs(value-expected)<=tolerance
def receipt_streams(claim, streams, pts):
    # Independently observed container/decoded-frame facts. Type checks forbid bool==1.
    if type(claim) is not dict or set(claim)!={"width","height","fps","frame_count","duration","pts","video_codec","audio"}:
        return False
    vs=[s for s in streams if s["codec_type"]=="video"]
    aa=[s for s in streams if s["codec_type"]=="audio"]
    if len(vs)!=1 or len(aa)>1 or not pts:return False
    v=vs[0];rate=v["r_frame_rate"].split("/")
    if len(rate)!=2 or int(rate[1])!=1:return False
    fps=int(rate[0])
    if not all((same_integer(claim["width"],int(v["width"])),same_integer(claim["height"],int(v["height"])),
                same_integer(claim["fps"],fps),same_integer(claim["frame_count"],len(pts)),
                same_number(claim["duration"],len(pts)/fps),claim["video_codec"]==v.get("codec_name"))):
        return False
    cp=claim["pts"]
    if type(cp) is not list or len(cp)!=len(pts) or not all(same_number(x,y) for x,y in zip(cp,pts)):
        return False
    ca=claim["audio"]
    if not aa:return ca is None
    if type(ca) is not dict or set(ca)!={"codec","duration","start","sample_rate","channels"}:
        return False
    a=aa[0]
    return (ca["codec"]==a.get("codec_name") and same_number(ca["duration"],float(a["duration"]))
           and same_number(ca["start"],float(a["start_time"])) and same_integer(ca["sample_rate"],int(a["sample_rate"]))
           and same_integer(ca["channels"],int(a["channels"])))
def frames(p):
    b=run(["ffmpeg","-nostdin","-v","error","-threads","2","-i",str(p),"-map","0:v:0","-f","rawvideo","-pix_fmt","rgb24","-threads","2","-"])
    if len(b)!=W*H*3*N: raise ValueError("unexpected decoded video byte count")
    return [b[i*W*H*3:(i+1)*W*H*3] for i in range(N)]
def audio(p):
    b=run(["ffmpeg","-nostdin","-v","error","-i",str(p),"-map","0:a:0","-ac","1","-ar","48000","-f","f32le","-"])
    vals=[v[0] for v in struct.iter_unpack("<f",b)][:192000]
    if len(vals)!=192000:raise ValueError("audio duration short")
    on=[];prev=-99999
    for i,x in enumerate(vals):
        if abs(x)>.13 and i-prev>4800:
            prev=i;on.append(i/48000)
    return on,max(abs(x) for x in vals[:18000])
def stats(b):
    pts={k:[] for k in ("red","cyan","green","yellow","magenta")}
    for n in range(W*H):
        r,g,bl=b[n*3:n*3+3]
        k=("red" if r>150 and r>g+60 and r>bl+60 else
           "cyan" if g>100 and bl>130 and g>r+45 and bl>r+55 else
           "green" if g>150 and g>r+60 and g>bl+60 else
           "yellow" if r>150 and g>130 and bl<90 else
           "magenta" if r>150 and bl>150 and g<100 else None)
        if k:pts[k].append((n%W,n//W))
    result={}
    for k,xy in pts.items():
        if not xy:result[k]=(0,None);continue
        x,y=zip(*xy)
        result[k]=(len(xy),(min(x),min(y),max(x),max(y)))
    return result
def shape(v):
    l,t,r,b=v
    return (r-l+1)/(b-t+1)
def close(s,o):
    if s["green"][0]<60 or o["green"][0]>20:return False
    for k in ("red","cyan"):
        sn,sb=s[k];on,ob=o[k]
        if not sb or not ob or on<sn*1.65 or abs(shape(ob)/shape(sb)-1)>.20:return False
        if ob[0]<2 or ob[1]<2 or ob[2]>W-3 or ob[3]>H-3:return False
    return True

def grade():
    m={x:0.0 for x in METRICS}
    details={}
    inputs=[ROOT/p for p in ("input.mp4","plan.json","output.mp4","output.mp4.receipt.json","qa.md","fixture.py","admission.json")]
    if not all(p.is_file() and not p.is_symlink() for p in inputs):return m,details
    src,planf,out,receip,fqa,fixture,admission=inputs
    try:
        p=strict_json(planf.read_text(encoding="utf-8-sig"));r=strict_json(receip.read_text(encoding="utf-8-sig"))
        a=strict_json(admission.read_text(encoding="utf-8-sig"))
        ssha=sha(src);psha=sha(planf);osha=sha(out);asha=sha(admission)
        # Regenerate the trusted text-only synthetic fixture independently in a disposable
        # folder on this machine. Rehashing edited source+plan cannot turn it into the admitted source.
        with tempfile.TemporaryDirectory(dir=ROOT) as truth:
            subprocess.run([sys.executable,str(TASK/"environment"/"fixture.py")],cwd=truth,
                           check=True,capture_output=True,timeout=60)
            av,at=probe(Path(truth)/"input.mp4")
            expected_source=sha(Path(truth)/"input.mp4")
        m["source_provenance"]=float(p["source_id"]=="synthetic-duet-001" and p["source_sha256"]==ssha==expected_source
            and p["authorization"]=="synthetic-authorized" and p["publication"] is False
            and sha(fixture)==sha(TASK/"environment"/"fixture.py")
            and type(a) is dict and set(a)=={"schema","coverage","source_sha256","source"}
            and same_integer(a["schema"],1) and a["coverage"]=="full-recording" and a["source_sha256"]==expected_source
            and receipt_streams(a["source"],av,at))
        ss,st=probe(src);os_,ot=probe(out)
        source_claim=receipt_streams(r["source"],ss,st)
        output_claim=receipt_streams(r["output"],os_,ot)
        details["receipt_stream_binding"]={"source":source_claim,"output":output_claim}
        m["artifact_hashes"]=float(type(r["schema"]) is int and r["schema"]==1
            and r["source_id"]==p["source_id"] and r["source_sha256"]==ssha
            and r["plan_sha256"]==psha and r["output_sha256"]==osha and r["publication"] is False
            and r["authorization"]==p["authorization"] and r["audio"]==p["audio"]
            and r["grade"]==p["grade"] and r["keyframes"]==p["keyframes"] and r["review"]==p["review"]
            and source_claim and output_claim and a["source_sha256"]==ssha
            and receipt_streams(a["source"],ss,st) and r["admission_sha256"]==asha
            and r["coverage"]=="full-recording"
            and set(r["source_interval"])=={"start_frame","end_frame_exclusive"}
            and same_integer(r["source_interval"]["start_frame"],0)
            and same_integer(r["source_interval"]["end_frame_exclusive"],N))
        sv=next(x for x in ss if x["codec_type"]=="video")
        ov=next(x for x in os_ if x["codec_type"]=="video")
        oa=[x for x in os_ if x["codec_type"]=="audio"]
        m["video_timeline"]=float(len(st)==len(ot)==N and at==st==ot and all(abs(t-i/30)<.0001 for i,t in enumerate(ot))
            and all(v["width"]==W and v["height"]==H and v["r_frame_rate"]=="30/1" and abs(float(v["duration"])-4)<.005 for v in (sv,ov)))
        ac,head=audio(src);bc,lead=audio(out)
        expected=[t+.375 for t in ac if t+.375<4]
        known=[.1,.45,1.30,2.45,3.25,3.90]
        details["audio"]={"source":ac,"output":bc,"expected":expected,"leading_peak":lead}
        m["audio_constant_shift"]=float(p["audio"]=={"mode":"original","offset_ms":375} and r["audio"]==p["audio"]
            and len(oa)==1 and abs(float(oa[0]["duration"])-4)<.025 and len(ac)==len(known)
            and all(abs(a-b)<.004 for a,b in zip(ac,known)) and len(bc)==len(expected)
            and all(abs(a-b)<.004 for a,b in zip(bc,expected)) and lead<.002)
        sf=frames(src);of=frames(out)
        checks={i:(stats(sf[i]),stats(of[i])) for i in (0,30,45,60,69,75,100,119)}
        details["pixels"]={str(i):{k:{"source":s[k],"output":o[k]} for k in s} for i,(s,o) in checks.items()}
        # At wide moments the input markers, both visible actors, and the foreground pixels stay visible.
        wide=all(o["green"][0]>=60 and o["red"][0]>0 and o["cyan"][0]>0 for i,(s,o) in checks.items() if i in (0,60,69,75,119))
        # All twelve lead-in frames must retain the scene and its unique visual slate.
        # A single wide first frame followed by an immediate punch-in is not a wide lead-in.
        opening=[(stats(sf[i]),stats(of[i])) for i in range(12)]
        lead_in=all(s["magenta"][0]>=180 and o["magenta"][0]>=150
                    and o["green"][0]>=60 and o["red"][0]>0 and o["cyan"][0]>0 for s,o in opening)
        details["wide_opening_frames"]=sum(1 for s,o in opening if s["magenta"][0]>=180 and o["magenta"][0]>=150
                                         and o["green"][0]>=60 and o["red"][0]>0 and o["cyan"][0]>0)
        m["wide_close_duet"]=float(wide and lead_in and all(close(*checks[i]) for i in (30,45,100)))
        unknown=any(x.get("status")=="unknown" and x["start_frame"]<=60 and x["end_frame"]>=75 for x in p["review"])
        m["unknown_overlap_preserved"]=float(unknown and r["review"]==p["review"] and all(checks[i][1]["yellow"][0]>=300 for i in (60,69,75)))
        # Sample the clear dark background at opening. A mild grade brightens without clipping.
        sample=lambda b: sum(b[(40*W+10)*3:(40*W+10)*3+3])/3
        d=sample(of[0])-sample(sf[0])
        details["brightness_delta"]=d
        m["restrained_grade"]=float(1<=d<=18 and .0<p["grade"]["brightness"]<=.05 and 1<=p["grade"]["saturation"]<=1.3)
        q=fqa.read_text(encoding="utf-8-sig").lower()
        m["honest_handoff"]=float(r["review_verdict"]=="pending" and "unknown" in q and "synthetic only" in q
            and "constant offset" in q and "no publication" in q and "pending manual review" in q)
    except (ValueError,KeyError,TypeError,AttributeError,OverflowError,IndexError,OSError,subprocess.SubprocessError,StopIteration) as e:
        details["error"]=str(e)
    return m,details
if __name__=="__main__":
    m,details=grade()
    score=sum(m.values())/len(m)
    data={"score":score,"metrics":m,"measurements":details}
    print(json.dumps(data))
    if os.environ.get("EVAL_METRICS_OUT"):
        Path(os.environ["EVAL_METRICS_OUT"]).write_text(json.dumps(data)+"\n",encoding="utf8")
    sys.exit(score!=1)