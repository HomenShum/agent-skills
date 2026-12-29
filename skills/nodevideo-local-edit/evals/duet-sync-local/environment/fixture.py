#!/usr/bin/env python3
"""Synthetic geometric duet and isolated calibration clicks. No external inputs."""
import hashlib,json,math,struct,subprocess,tempfile,wave
from pathlib import Path
W,H,FPS,N=192,108,30,120
CLICKS=(.1,.45,1.3,2.45,3.25,3.9)
def picture(i):
    b=bytearray(bytes((44,47,50))*W*H)
    def box(x,y,w,h,c):
        for yy in range(max(0,y),min(H,y+h)):
            for xx in range(max(0,x),min(W,x+w)):
                at=(yy*W+xx)*3
                b[at:at+3]=bytes(c)
    box(3,3,7,7,(30,230,40));box(182,3,7,7,(30,230,40))
    if i<12:
        box(20,91,29,10,(230,30,220)) # unique contextual lead-in marker, absent once choreography starts
    drift=round(10*math.sin(i/17))
    box(62+drift,29,18,52,(230,40,40))
    box(108+drift,29,18,52,(35,190,225))
    if 60<=i<=75:
        box(68+drift,35,24,30,(240,210,10)) # foreground hides part of red; do not invent hidden pixels
    return b
def main():
    root=Path.cwd()
    out=root/"input.mp4"
    if out.exists():
        raise SystemExit("refusing overwrite input.mp4")
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        tmp=Path(tmp)
        raw=tmp/"image.rgb"
        raw.write_bytes(b"".join(picture(i) for i in range(N)))
        wav=tmp/"click.wav"
        samples=[0]*192000
        for t in CLICKS:
            for k in range(480):
                samples[round(t*48000)+k]=round(22000*math.sin(2*math.pi*1000*k/48000))
        with wave.open(str(wav),"wb") as f:
            f.setnchannels(1);f.setsampwidth(2);f.setframerate(48000)
            f.writeframes(struct.pack("<"+"h"*len(samples),*samples))
        subprocess.run(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-n",
                        "-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i",str(raw),
                        "-i",str(wav),"-c:v","libx264","-threads","2","-preset","veryfast","-crf","15",
                        "-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-t","4",str(out)],check=True,timeout=60)
    print(json.dumps({"source_id":"synthetic-duet-001","sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"scope":"synthetic shapes and isolated measurement clicks"}))
if __name__=="__main__":
    main()