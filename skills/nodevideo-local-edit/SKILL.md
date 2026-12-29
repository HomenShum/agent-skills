---
name: nodevideo-local-edit
description: "Use when an agent must turn authorized local dance or performance footage into a full-duration, audio-aligned, subject-focused edit with measured framing, honest occlusion handling, and reproducible export QA."
---

# NodeVideo local edit

Use this folder with any host that can read files and run approved local commands. The host plans the edit; deterministic tools render and measure it. No model key, subscription, remote inference or installation is assumed.

## 1. Establish the footage and result

- Resolve exact source(s), intended dancer(s) by user-drawn box/position or clothing, output aspect, original or muted audio, any expected crop/reveal moments. Do not infer a person's identity from a face.
- Admit only authorized local/connected originals before copying or preprocessing. Freeze the original's exact SHA-256, decoded frame count and timestamps, dimensions, duration, codecs, audio stream start/duration, and rights basis. Keep the original read-only and retain the admission manifest digest independently of the editable working copy (see [local rendering](references/local-render.md)). Render from the original or a byte-identical private copy.
- Define the finish line before editing: first recorded frame through the last, including the original establishing lead-in before the beat, not just the choreography. Preserve normal speed and authorized original audio, with no unexplained clipping or stretch. Only trim when explicitly requested; keep the full edit and the shorter, separately labeled derivative with explicit original source in/out frames. Do not overwrite originals.
- If source recording ends, another take is not evidence of its missing motion. Mark inferred material as such; obtain approval for anything beyond observed editing.

## 2. Choose the cheapest adequate method

Try existing local NodeVideo/manual crop or FFmpeg first. Reuse existing local tracking and pose models only if available and verified for this exact task. Prefer manual checkpoints for difficult occlusion. A model can help propose points; it cannot certify identity. Do not download weights, start a provider, upload private footage, spend, or post without separate authorization.

Use [workflow details](references/workflow.md) for decisions, including pose/colour tracking, scene-specific camera motion, grading, and review. Use [local rendering](references/local-render.md) for the bundled deterministic manual-keyframe tool. Its scope is intentionally narrower than NodeVideo's app.

## 3. Plan with observable evidence

1. At known source times, record normalized subject bounding boxes and confidence. For a duet, use the union of both selected visible extents.
2. Retain the establishing lead-in wide when context adds value, not just one wide first frame. Ease into the selected dancers at the first movement or verified beat. Briefly reveal the full group during an agreed choreography accent, overlap, or loss; ease back only when visible and verified. Avoid constant jitter, fisheye distortion or arbitrary speed changes.
3. Set fixed audio offset separately from video. Positive delays sound; negative advances it. Use at least three visual/audio anchors widely separated in time; if offsets vary materially, it is drift, not a fixed offset. Never claim to recover missing sound. Keep audio within the source video duration; cut what passes an end and pad unavailable endpoint with silence.
4. Apply restrained grading (exposure, contrast/saturation, clarity). Check bright areas, skin, and compression. Blur/sharpening cannot recover unseen anatomy or missing detail.
5. Save a plan and evidence ledger before rendering. Every uncertain transfer, lost track, hidden limb or identity ambiguity stays flagged; never clear a flag because two boxes agree or a similar outfit looks right.

## 4. Render locally and review independently

Run a bounded lower-resolution preview, compare source and candidate at exact times including opening, reveal, fastest movement, occlusions, return and ending. Inspect full playback. Compare measured frame count/timestamps and duration against the frozen admitted original, not merely the file passed to an editor; check audio stream and sync anchors, visible target bounds, crop acceleration, orientation/aspect, clipping, edge warps, and source/output hashes. A tiny decoded pixel difference from encoding is not packet equality. Record what failed and what was not tested.

For approved local exports, the bundled runner supports constant-rate source and explicit keyframes. For unsupported input, do not silently drop or alter audio, speed or identity; give a concrete blocker. Use separate names for versions. Do not claim post-ready on an unreviewed or synthetic-only result.

## 5. Handoff

Return the private export path, original/input/output hashes and admission digest, full-recording or explicitly trimmed source interval, plan, before/after checkpoints, verification receipt, remaining warnings and exact next action. A published demo must be synthetic or specifically authorized for its full audience and audio rights. Keep source files, faces, credentials, local paths and private comparisons out of public artifacts. Never fetch/recreate a protected recording; for a missing commercial track, report confirmed track/segment if available and give platform-library placement instructions instead of adding it.

## Limits

This is a portable procedure and local manual renderer, not a universal tracking model, automatic beat finder, generative repair or mobile browser release. The synthetic fixture tests known target motion and clicks, not real dancer identity or music rights. Work across hosts is unmeasured; use the eval before adopting.

See [worked example](examples/worked.md), [local rendering](references/local-render.md), and [synthetic eval](evals/duet-sync-local/instruction.md).