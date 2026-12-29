#!/usr/bin/env python3
"""Local-only manual camera + original audio shift. Python stdlib; existing ffmpeg/ffprobe."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from fractions import Fraction

FPS = {24, 25, 30, 50, 60}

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
def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def run(args):
    return subprocess.run(args, check=True, capture_output=True, timeout=600).stdout

def probe(path):
    info = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]))
    videos = [s for s in info["streams"] if s["codec_type"] == "video"]
    audios = [s for s in info["streams"] if s["codec_type"] == "audio"]
    if len(videos) != 1 or len(audios) > 1:
        raise ValueError("single video and at most one audio stream required")
    v = videos[0]
    rate = Fraction(v["r_frame_rate"])
    if rate.denominator != 1 or int(rate) not in FPS:
        raise ValueError("unsupported frame rate; no retiming")
    fps = int(rate)
    frames = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                             "-show_frames", "-show_entries", "frame=best_effort_timestamp_time",
                             "-of", "json", str(path)]))["frames"]
    pts = [float(f["best_effort_timestamp_time"]) for f in frames]
    if not pts or len(pts) > fps * 600 or any(abs(p - i/fps) > .0001 for i, p in enumerate(pts)):
        raise ValueError("nonzero-start, discontinuous, VFR or >10-minute source; no retiming")
    dur = len(pts)/fps
    if abs(float(v.get("duration", dur))-dur) > .005:
        raise ValueError("ambiguous video duration")
    # Rotation must be handled explicitly, not silently changing coordinate space.
    if any(x.get("rotation", 0) for x in v.get("side_data_list", [])) or v.get("tags", {}).get("rotate", "0") != "0":
        raise ValueError("rotated source requires explicit orientation normalization")
    if v.get("sample_aspect_ratio", "1:1") not in ("1:1", "N/A"):
        raise ValueError("non-square source pixels require explicit normalization")
    audio = None
    if audios:
        a = audios[0]
        audio = {"codec": a.get("codec_name"), "duration": float(a.get("duration", "nan")),
                 "start": float(a.get("start_time", "nan")), "sample_rate": int(a.get("sample_rate", 0)),
                 "channels": int(a.get("channels", 0))}
    return {"width": v["width"], "height": v["height"], "fps": fps,
            "frame_count": len(pts), "duration": dur, "pts": pts,
            "video_codec": v.get("codec_name"), "audio": audio}

def admit(source, manifest):
    """Freeze the original before any working-copy preprocessing."""
    source,manifest = source.resolve(),manifest.resolve()
    if not source.is_file() or source == manifest or manifest.exists():
        raise ValueError("original file and new admission manifest path required; refusing overwrite")
    digest = sha(source)
    info = probe(source)
    if sha(source) != digest:
        raise ValueError("original changed during admission")
    record = {"schema":1,"coverage":"full-recording","source_sha256":digest,"source":info}
    raw = (json.dumps(record,indent=2,allow_nan=False)+"\n").encode("utf-8")
    with manifest.open("xb") as f:
        f.write(raw)
    return hashlib.sha256(raw).hexdigest(),record

def check_admission(manifest, pinned_digest, source_digest, info):
    if not manifest.is_file():
        raise ValueError("admission manifest missing; admit the authorized original before editing")
    raw = manifest.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pinned_digest:
        raise ValueError("admission digest mismatch; do not regenerate it from a working copy")
    record = strict_json(raw.decode("utf-8"))
    if (type(record) is not dict or set(record)!={"schema","coverage","source_sha256","source"}
            or type(record["schema"]) is not int or record["schema"]!=1 or record["coverage"]!="full-recording"):
        raise ValueError("invalid full-recording admission")
    if record["source_sha256"] != source_digest:
        raise ValueError("input is not byte-identical to admitted original; no pretrim or replacement")
    if json.dumps(record["source"],sort_keys=True,allow_nan=False)!=json.dumps(info,sort_keys=True,allow_nan=False):
        raise ValueError("input stream or decoded timeline differs from admission")
    return record["source"]

def num(v, low, high, name):
    if type(v) not in (int,float) or not math.isfinite(v) or not low <= v <= high:
        raise ValueError("invalid " + name)
    return v

def integer(v, low, high, name):
    if type(v) is not int:
        raise ValueError("integer required: " + name)
    return num(v, low, high, name)

def validate(plan, src, info):
    if type(plan.get("schema")) is not int or plan["schema"] != 1:
        raise ValueError("unsupported plan schema")
    if not isinstance(plan.get("source_id"), str) or not plan["source_id"].strip():
        raise ValueError("source ID required")
    if plan.get("source_sha256") != sha(src):
        raise ValueError("source digest mismatch")
    if plan.get("authorization") not in ("authorized-local", "synthetic-authorized") or plan.get("publication") is not False:
        raise ValueError("authorized local input and no publication required")
    w = integer(plan.get("width"), 2, 2160, "width")
    h = integer(plan.get("height"), 2, 3840, "height")
    if w % 2 or h % 2:
        raise ValueError("positive even dimensions required")
    mode = plan["audio"]["mode"]
    offset = integer(plan["audio"]["offset_ms"], -2000, 2000, "offset_ms")
    if mode == "original":
        a = info["audio"]
        if not a or not math.isfinite(a["duration"]+a["start"]) or abs(a["start"]) > .001 or abs(a["duration"]-info["duration"]) > .025:
            raise ValueError("original audio missing or ambiguous timeline; no silent fallback")
        if a["channels"] not in (1,2) or abs(offset)/1000 >= info["duration"]:
            raise ValueError("unsupported original audio or offset outside clip")
    elif mode != "mute" or offset != 0:
        raise ValueError("mute requires zero offset, original requires an original stream")
    g = plan.get("grade", {})
    num(g.get("brightness",0), -.05, .05, "brightness")
    num(g.get("saturation",1), .7, 1.3, "saturation")
    num(g.get("sharpen",0), 0, .5, "sharpen")
    ks = plan.get("keyframes", [])
    if not 2 <= len(ks) <= 120:
        raise ValueError("2 to 120 explicit keyframes required")
    prev = -1
    for k in ks:
        n = integer(k["frame"], 0, info["frame_count"]-1, "keyframe index")
        if n <= prev:
            raise ValueError("keyframes must be ordered and unique")
        prev = n
        for kname in ("cx","cy"):
            num(k[kname],0,1,kname)
        num(k["zoom"],1,3,"zoom")
        if not isinstance(k.get("reason"), str) or not k["reason"].strip():
            raise ValueError("keyframe reason required")
    if ks[0]["frame"] != 0 or ks[-1]["frame"] != info["frame_count"]-1:
        raise ValueError("keyframes must cover entire source")
    review = plan.get("review")
    if not isinstance(review,list):
        raise ValueError("explicit review ledger required")
    for r in review:
        a = integer(r["start_frame"],0,info["frame_count"]-1,"review start")
        b = integer(r["end_frame"],a,info["frame_count"]-1,"review end")
        if r.get("status") not in ("observed","inferred","unknown") or not isinstance(r.get("reason"), str) or not r["reason"].strip():
            raise ValueError("invalid review provenance")
    return w,h,mode,offset,g,ks

def interp(keys, field):
    """Smoothstep per interval, exact endpoints; evaluated on output frame index."""
    out = str(keys[-1][field])
    for a,b in reversed(list(zip(keys,keys[1:]))):
        t = f"clip((on-{a['frame']})/{b['frame']-a['frame']},0,1)"
        v = f"{a[field]}+({b[field]-a[field]})*({t})*({t})*(3-2*({t}))"
        out = f"if(lte(on,{b['frame']}),{v},{out})"
    return out

def render(source, plan_path, output, manifest, pinned_digest):
    source,plan_path,output,manifest = (p.resolve() for p in (source,plan_path,output,manifest))
    receipt_path = output.with_suffix(output.suffix+".receipt.json")
    temp = output.with_name(output.stem+".partial"+output.suffix)
    if not source.is_file() or not plan_path.is_file() or output.suffix.lower() != ".mp4":
        raise ValueError("local source/plan and MP4 output required")
    if source in (output,temp,receipt_path) or manifest in (output,temp,receipt_path) or any(p.exists() for p in (output,temp,receipt_path)):
        raise ValueError("refusing overwrite of source or output")
    before = sha(source)
    info = probe(source)
    original = check_admission(manifest,pinned_digest,before,info)
    plan = strict_json(plan_path.read_text(encoding="utf-8-sig"))
    w,h,mode,offset,g,ks = validate(plan,source,info)
    fps,N,dur = info["fps"],info["frame_count"],info["duration"]
    scale = min(w/info["width"],h/info["height"])
    fw = max(2,int(info["width"]*scale)//2*2)
    fh = max(2,int(info["height"]*scale)//2*2)
    px,py = ((w-fw)//2)//2*2,((h-fh)//2)//2*2
    vf = (f"scale={fw}:{fh}:flags=lanczos,pad={w}:{h}:{px}:{py}:black,setsar=1,"
          f"zoompan=z='{interp(ks,'zoom')}':x='clip({px}+({interp(ks,'cx')})*{fw}-iw/zoom/2,0,iw-iw/zoom)'"
          f":y='clip({py}+({interp(ks,'cy')})*{fh}-ih/zoom/2,0,ih-ih/zoom)':d=1:s={w}x{h}:fps={fps},"
          f"eq=brightness={g.get('brightness',0)}:saturation={g.get('saturation',1)}")
    if g.get("sharpen",0):
        vf += f",unsharp=5:5:{g['sharpen']}:5:5:0"
    args = ["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-n","-threads","2","-i",str(source),
            "-map","0:v:0","-filter:v",vf,"-filter_threads","2","-c:v","libx264","-threads","2",
            "-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-map_metadata","-1"]
    if mode=="original":
        samples = N*48000//fps
        steps = ["aresample=48000"]
        if offset>0:
            steps += [f"adelay={offset}:all=1"]
        elif offset<0:
            steps += [f"atrim=start_sample={-offset*48}","asetpts=PTS-STARTPTS"]
        steps += ["apad",f"atrim=end_sample={samples}"]
        args += ["-map","0:a:0","-filter:a",",".join(steps),"-c:a","aac","-b:a","160k"]
    else:
        args += ["-an"]
    args += ["-t",f"{dur:.9f}","-movflags","+faststart",str(temp)]
    try:
        run(args)
        result=probe(temp)
        if sha(source)!=before or sha(manifest)!=pinned_digest:
            raise ValueError("source or admission changed during export")
        if (result["frame_count"]!=original["frame_count"] or result["fps"]!=original["fps"]
                or result["pts"]!=original["pts"] or (result["width"],result["height"])!=(w,h)):
            raise ValueError("decoded output video timing or dimensions did not match admitted original and plan")
        a=result["audio"]
        if mode=="original" and (not a or not math.isfinite(a["duration"]+a["start"]) or abs(a["duration"]-dur)>.025 or abs(a["start"])>.001):
            raise ValueError("output audio timeline did not match; do not publish")
        if mode=="mute" and a:
            raise ValueError("unexpected audio")
        temp.rename(output)
        receipt={"schema":1,"source_id":plan["source_id"],"source_sha256":before,"plan_sha256":sha(plan_path),
                 "output_sha256":sha(output),"source":info,"output":result,"audio":plan["audio"],
                 "admission_sha256":pinned_digest,"coverage":"full-recording",
                 "source_interval":{"start_frame":0,"end_frame_exclusive":original["frame_count"]},
                 "grade":g,"keyframes":ks,"review":plan["review"],"publication":False,
                 "authorization":plan["authorization"],"review_verdict":"pending",
                 "ffmpeg":run(["ffmpeg","-version"]).decode(errors="replace").splitlines()[0],
                 "limits":"Stream/PTS verification only; no automatic identity, visual acceptance, rights, or drift proof."}
        receipt_path.write_text(json.dumps(receipt,indent=2)+"\n", encoding="utf-8")
        return receipt
    finally:
        if temp.exists():
            temp.unlink()

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--admit",nargs=2,type=Path,metavar=("ORIGINAL","MANIFEST"),
                   help="Freeze the authorized original before preprocessing; print the digest to retain independently.")
    p.add_argument("--admission",type=Path,help="Manifest made from the authorized original")
    p.add_argument("--admission-sha256",help="Independently retained admission digest")
    for name in ("source","plan","output"):
        p.add_argument(name,type=Path,nargs="?")
    a=p.parse_args()
    try:
        if a.admit:
            if any((a.source,a.plan,a.output,a.admission,a.admission_sha256)):
                p.error("--admit ORIGINAL MANIFEST is a separate pre-edit operation")
            digest,record=admit(*a.admit)
            print(json.dumps({"admission_sha256":digest,"source_sha256":record["source_sha256"],
                              "frame_count":record["source"]["frame_count"],"duration":record["source"]["duration"]}))
        else:
            if not all((a.source,a.plan,a.output,a.admission,a.admission_sha256)):
                p.error("full-recording render requires source plan output --admission MANIFEST --admission-sha256 PIN; first admit the authorized original")
            r=render(a.source,a.plan,a.output,a.admission,a.admission_sha256)
            print(json.dumps({"output_sha256":r["output_sha256"],"frame_count":r["output"]["frame_count"],
                              "duration":r["output"]["duration"],"coverage":r["coverage"],"verdict":r["review_verdict"]}))
    except (ValueError,KeyError,TypeError,AttributeError,OverflowError,OSError,subprocess.SubprocessError) as e:
        print(f"Render held: {e}",file=sys.stderr)
        sys.exit(1)