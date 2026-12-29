# Local manual renderer

Requires an already installed FFmpeg and FFprobe on PATH, Python 3.11+ (repo-wide harness may require 3.12), and a writable private output directory. No API key, network, weights or installs. Windows: use python; Unix: python3 if installed. Keep the complete skill folder together. Run this command from that folder, or supply the actual path to its script and input/plan/output paths. A NodeVideo checkout is not required.

First admit the authorized original, **before** trimming, transcoding, copying or making a proxy. This does not change the media:

~~~sh
python3 scripts/render_edit.py --admit original.mp4 admission.json
~~~

Keep the printed admission SHA-256 in the task's trusted ledger, separately from editable working files. The manifest records the original media hash, decoded frame count and all timestamps, stream facts and full-recording coverage. Do not overwrite or regenerate it from a shortened working clip. Render using the original or a byte-identical copy. Replace PIN with the admission digest retained at admission time (do not derive a new pin from the working file):

~~~sh
python3 scripts/render_edit.py original.mp4 plan.json output.mp4 --admission admission.json --admission-sha256 PIN
~~~

The earlier three-argument command now stops with an actionable missing-admission error; there is no unverified fallback labeled full-recording. The pin is a caller trust boundary: this cannot determine whether a caller selected the wrong original before admission, or replaced both the admission and its separately retained digest. Only the host's original-selection evidence can establish that.

Use explicit JSON:

~~~json
{
  "schema": 1,
  "source_id": "take-1",
  "source_sha256": "replace-with-admitted-original-sha256",
  "authorization": "authorized-local",
  "publication": false,
  "width": 192,
  "height": 108,
  "audio": {"mode": "original", "offset_ms": 375},
  "grade": {"brightness": 0.02, "saturation": 1.06, "sharpen": 0.15},
  "keyframes": [
    {"frame": 0, "cx": 0.5, "cy": 0.5, "zoom": 1, "reason": "wide-opening"},
    {"frame": 119, "cx": 0.5, "cy": 0.5, "zoom": 1, "reason": "wide-outro"}
  ],
  "review": [{"start_frame": 60, "end_frame": 75, "status": "unknown", "reason": "overlap; no hidden reconstruction"}]
}
~~~

Coordinates are normalized in the original, not the output. Frame index is zero-based; keyframes must span the admitted original's first and last recorded frame and be strictly ordered. Keep the actual establishing footage wide until the verified onset when appropriate. The renderer fits and pads the source into the output aspect (no distortion), then smoothly interpolates center and zoom over that canvas; zoom 1 includes the full source. Zooming into the canvas resamples pixels and may lose detail. Prefer delivery dimensions appropriate to the source. Use observed positions and verify safe margins for selected bodies; this script never chooses, tracks or recognizes a person.

Audio mode original requires one readable original audio track with zero start and matching duration; it decodes/re-encodes AAC, not bit-level audio copy. Offset is whole milliseconds within +/-2000. Mode mute removes audio and requires offset zero; choose only when requested/authorized. Fixed duration is determined from verified CFR source frames; variable frame rate, nonzero starts, ambiguous stream topology and unsupported frame rates stop instead of silently retiming. Full recording only, no trims. Output is local, never published. Clipping/hidden limbs, drift and audio rights still require human review.

The runner writes a receipt next to the output with source/admission/plan/output hashes, full-recording coverage and original interval [0, frame_count), observed timestamps/stream counts, tool version, applied options, and explicit unverified visual/rights/identity claims. It checks output timestamps and frame count against the frozen admission and independently verifies the admitted source hash again before export. Review entries in the plan stay intact. Reopening/stream equality is necessary, not a visual acceptance certificate: inspect the establishing lead-in itself, not just a wide first frame. Renderer refuses overwrite and rejects plans requesting publication. No audio is fetched or generated; the eval's isolated click signal is synthetic non-music used for measurement.

## Explicitly requested trim (separate derivative)

Keep the verified full-recording output and admission/receipt unchanged. Only when the user requests a shorter version, record the requested original source interval as [start_frame, end_frame_exclusive), and cut the full output to a distinctly named derivative. For example, on the 30 fps fixture with original-aligned audio, the interval [12,120) is [0.4 s,4 s):

~~~sh
ffmpeg -nostdin -n -i output.mp4 -vf "trim=start_frame=12:end_frame=120,setpts=PTS-STARTPTS" -af "atrim=start=0.4:end=4,asetpts=PTS-STARTPTS" -r 30 -fps_mode cfr -t 3.6 -c:v libx264 -pix_fmt yuv420p -c:a aac trimmed-derivative.mp4
~~~

This is a separate operation, not a trim mode of the full renderer. Label it trimmed-derivative, retain the original admission and full-output hashes, record the interval and derivative hash separately; never attach the full-recording receipt to it. Verify decoded 108 frames and the matching audio segment for this example. With real footage, derive the frame/time bounds from observed source timestamps and handle muted audio separately.

Run the tiny fixture/eval using the repository's Skill2Env-style gate, or the Python solution/verifier directly in separate copies of the synthetic environment. See [eval instructions](../evals/duet-sync-local/instruction.md). Do not use fixture to claim tracking accuracy.
## Reproduce without repository installation

The following creates a fresh temporary workspace and runs the synthetic reference, verifier, and adversarial checks. Use installed tools only; no network, credentials, private media, or NodeVideo checkout.

Linux/macOS (from the copied skill folder):

~~~sh
SKILL="$(pwd)"
WORK="$(mktemp -d)"
cp "$SKILL/evals/duet-sync-local/environment/"* "$WORK/"
cd "$WORK"
python3 "$SKILL/evals/duet-sync-local/solution/solve.py"
python3 "$SKILL/evals/duet-sync-local/tests/verify.py"
python3 "$SKILL/evals/duet-sync-local/tests/mutation_check.py" "$WORK"
~~~

Windows PowerShell (from the copied skill folder):

~~~powershell
$Skill = (Get-Location).Path
$Work = Join-Path ([System.IO.Path]::GetTempPath()) ("nodevideo-synthetic-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $Work | Out-Null
Copy-Item "$Skill/evals/duet-sync-local/environment/*" -Destination $Work
Set-Location $Work
python "$Skill/evals/duet-sync-local/solution/solve.py"
python "$Skill/evals/duet-sync-local/tests/verify.py"
python "$Skill/evals/duet-sync-local/tests/mutation_check.py" "$Work"
~~~

Use a fresh directory for each attempt. Inspect program exit codes; a failed prerequisite is a blocker, not a passing check. Reference output should score 1.0, and all 29 adversarial checks should report rejection and both controls should pass (self-consistent shortened admission exposes the trust boundary, distinct requested trim preserves its full output). Run the repository's native sanity gate (no-op 0, reference 1) on POSIX; the generic runner uses Bash/process groups and is not certified on native Windows. Direct Python commands are the narrower Windows path. No cross-host skill-discovery or real footage accuracy is proven by this exercise.
