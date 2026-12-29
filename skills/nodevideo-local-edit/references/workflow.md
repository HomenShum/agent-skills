# Observable editing workflow

| Stage | Input | Output / decision |
|---|---|---|
| Source | Authorized local original before preprocessing | Immutable hash, decoded frame count/timestamps, duration, audio start/duration, role and rights; retain admission digest apart from working files |
| Observe | Manual or existing local tracker | Time-bound subject boxes, visible extents, confidence, known gaps |
| Plan | Requested aspect, choreography and audio anchors | Piecewise camera keyframes with wide opening/reveals, offset, grade, review ledger |
| Render | Admitted original (or byte-identical copy) + frozen plan | Named full-recording derivative, no overwrite; preview before full export |
| QA | Frozen admitted original and derivative | Decoded frame/stream parity, sync anchors, visual lead-in and source/output checks, residual defects |
| Review | Exact receipts | Accept, revise a bounded defect, or hold; publication separately authorized |

## Camera rules

Use one or two selected boxes. A tracking stream is not evidence of identity. Preserve the manual mark and flag competing or partial poses, long gaps, data loss and implausible jumps. Do not use a color-only match to erase a prior pose identity warning. If unable to determine subject: show wide or hold crop; no fake confidence. If body shape is reliable, use torso continuity and visible extremities, not raw color-sum that rewards larger background regions. Treat two reports as duplicate only when meaningful visible joint geometry agrees; near torsos with distinct limb poses are competitors. Keep user-drawn correction anchors separate from model proposals. Keep the recorded establishing lead-in, not only one wide frame; start wide, move smoothly at the verified movement/beat, use small intentional accents, and let visibility guide returning to close. In a duet, frame the union plus safe margin, not average centers alone.

For each sample, record source time/frame, selected visible bounds, crop bounds, confidence/reason, and whether the other limb/person is actually observable. A full person is not just a detected center; check hands/feet while they swing, source edges, and group context. Keep at least one unreviewed interval reserved for independent verification if iterating. Do not adjust thresholds on withheld examples.

## Timing and sound

Offset is constant, not time stretching or drift correction. Confirm the same duration, frame count and timestamps before/after. Compare three widely separated anchors; report residual error at all, not only the aligned one. If source audio absent, unsupported, clipped or rights unavailable, refuse nonzero offset or render muted only when user wants that. Silence is not successful audio recovery. Original authorized source audio can be shifted; do not fetch recordings or protected melodies. If user wants an Instagram music overlay, identify search terms and exact offset/excerpt only when confirmed, then use the user's authorized platform music library. Public examples use synthetic click sounds or muted rights-cleared material.

## Picture and grading

Never stretch a frame to a different aspect; crop or letterbox with an explicit policy. Keep original speed. Use camera motion/zoom smoothing. Score framing against visible bounds, not the box alone. Compare highlights and subject legibility before/after. Optional conservative grade and sharpen are not resolution restoration; no invented skin, pose, or detail. Preserve source pixels where possible; inferences require provenance.

## Acceptance

- Freeze original bytes and decoded timeline before preprocessing. Verify the input against that admission and output reopens with the first through last recorded frames. A self-consistent receipt for a pretrimmed input is not proof of the full original. Keep explicit trim derivatives separate with source in/out frames.
- Probe stream start, frame timestamps/count, dimensions and sample/audio length. Decode audio and inspect anchors, not just metadata. Check no unintended mute/offset/rate.
- Watch exact source and rendered moments: opening, fastest hands/feet, crossings, occlusions, wide reveal, return, ending. Review at slow/full speed; record manual corrections.
- Preserve a prior confirmed result on cancel/failure. Freeze the candidate by hash, independent reviewer when feasible. Stop with a concrete unresolved defect rather than rerun until a score looks good.
- Keep actual private evidence separate from public synthetic demos; claim only tested scope.

For an existing NodeVideo checkout, inspect the version's actual tool contracts; do not assume a site build is in public main. Public reference at [main snapshot 634eea2](https://github.com/HomenShum/NodeVideo/tree/634eea22eae301223722e3a1f01b10c926931c03): [smart reframe](https://github.com/HomenShum/NodeVideo/blob/634eea22eae301223722e3a1f01b10c926931c03/packs/smart-reframe/skill.md), [group performance](https://github.com/HomenShum/NodeVideo/blob/634eea22eae301223722e3a1f01b10c926931c03/packs/group-performance/skill.md), [source-only proof](https://github.com/HomenShum/NodeVideo/blob/634eea22eae301223722e3a1f01b10c926931c03/apps/eve-agent/agent/skills/source-only-proof/SKILL.md), [rights and provenance](https://github.com/HomenShum/NodeVideo/blob/634eea22eae301223722e3a1f01b10c926931c03/apps/eve-agent/agent/skills/rights-and-provenance/SKILL.md), [music handoff](https://github.com/HomenShum/NodeVideo/blob/634eea22eae301223722e3a1f01b10c926931c03/apps/eve-agent/agent/skills/music-handoff/SKILL.md). These are related procedures, not evidence that the exact hosted private editor or tracking candidate is public.