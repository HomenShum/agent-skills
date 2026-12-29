#!/usr/bin/env python3
import hashlib,json,subprocess,sys
from pathlib import Path
TASK=Path(__file__).resolve().parents[1]
SKILL=TASK.parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
subprocess.run([sys.executable,"fixture.py"],check=True)
renderer=str(SKILL/"scripts"/"render_edit.py")
admitted=subprocess.check_output([sys.executable,renderer,"--admit","input.mp4","admission.json"],text=True)
pin=json.loads(admitted)["admission_sha256"]
plan={"schema":1,"source_id":"synthetic-duet-001","source_sha256":sha("input.mp4"),
      "authorization":"synthetic-authorized","publication":False,"width":192,"height":108,
      "audio":{"mode":"original","offset_ms":375},"grade":{"brightness":.02,"saturation":1.06,"sharpen":.15},
      "keyframes":[{"frame":n,"cx":x,"cy":.51,"zoom":z,"reason":why} for n,x,z,why in [
          (0,.5,1,"wide-opening"),(12,.5,1,"opening-context"),(30,.55,1.5,"duet-focus"),
          (45,.52,1.5,"duet-dynamic"),(60,.5,1,"occlusion-wide"),(75,.5,1,"occlusion-wide"),
          (100,.47,1.5,"visible-duet-return"),(110,.5,1.35,"ease-out"),(119,.5,1,"full-outro")]],
      "review":[{"start_frame":60,"end_frame":75,"status":"unknown","reason":"Foreground covers visible red block; hidden pixels not reconstructed"}]}
Path("plan.json").write_text(json.dumps(plan,indent=2)+"\n",encoding="utf8")
subprocess.run([sys.executable,renderer,"input.mp4","plan.json","output.mp4",
                "--admission","admission.json","--admission-sha256",pin],check=True)
Path("qa.md").write_text("Decoded stream timing is checked; verifier separately measures pixels and isolated clicks. Unknown frames 60–75 retained for review. Constant offset is not drift repair. Synthetic only; pending manual review, no publication.\n",encoding="utf8")