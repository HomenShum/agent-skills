# Worked example: a short synthetic duet

A source is 192x108, 30fps with 120 frames. Two moving colored rectangles stand for dancers. A yellow foreground covers part of red for frames 60–75. Two green corner markers show the full scene and a magenta slate appears only in the first twelve frames, before the choreography. Six isolated calibration clicks (not music) occur at 0.10, 0.45, 1.30, 2.45, 3.25 and 3.90 seconds.

The user asks for the full 4 seconds, a natural wide opening, a closer duet crop, a wide reveal while the foreground hides the dancer, a return to focus, and audio 375ms later.

1. Generate once from the [synthetic fixture](../evals/duet-sync-local/environment/fixture.py); admit it with the renderer before making working copies; keep its ID, original hash, decoded timeline and admission digest in a trusted ledger. Do not overwrite it.
2. Declare first/last frame and explicit body/crop observations. Use wide zoom 1, close zoom 1.5, smooth keyframe transitions. Unknown overlap frames stay in the review ledger; do not claim to reconstruct them.
3. Run [local renderer](../scripts/render_edit.py) using the plan. No source audio substitution, no paid calls. Pass the separately retained admission digest. Preserve the first through last recorded frame, including the full wide opening.
4. Independently verify actual decoded output: full timeline, both colors whole in close moments, green markers visible at wide moments, magenta slate present through all twelve lead-in frames, yellow foreground retained, and five shifted clicks (last is beyond video end). Initial missing audio is silence.
5. Record pending manual review, not a final quality claim. This case is synthetic; the user still judges a real dance's style and body framing.

[Reference solution](../evals/duet-sync-local/solution/solve.py) and [verifier](../evals/duet-sync-local/tests/verify.py) are runnable locally. No binary samples are bundled; the generator creates them inside an isolated test folder.

## Use from a host agent

Copy this folder into the host's skill directory or give the host the path to SKILL.md. Example prompt: "Use nodevideo-local-edit. I authorize local editing of the selected clip only. Keep the first recorded frame through the last, including the wide establishing lead-in. Focus on the two marked dancers, reveal wide, and correct an existing audio lag using three anchors. Show me the private version and measured evidence. Do not start a paid service or post."

Do not copy the examples' source coordinates to real media. Provide user marks/observed times. The tool is optional; a host can use existing NodeVideo or another local editor with equivalent evidence. Host installation is explicit: the folder does not install, schedule or start itself.

## Result scope

A deterministic reference can pass the declared fixture without proving that Codex, Claude or Gemini benefited from the instructions. Run a cold A/B only with authorized host capacity and report each arm independently.