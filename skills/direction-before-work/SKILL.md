---
name: direction-before-work
description: "Use before planning or building when background, behavior, interactions, change shape, or the expected interface is still unclear for UI, API, data, agent, or incident work. Skip a full packet for a short change that is already obvious."
---

# Direction before work

Resolve the uncertainty that would make the build wrong. Use the smallest packet that answers it. Skip the packet for a typo, a copy edit, or an obvious one-line fix, and say that you skipped it.

A short direction still names the request, the relevant code, doc, or trace, and when that source was confirmed. Separate current evidence, reported claims, stale evidence, and synthetic examples. State current versus desired behavior, who is affected, why it matters, constraints, acceptance checks, unresolved questions, and what must not change.

Before adding a diagram, mock, or excerpt, name the question it answers. If it answers none, omit it. Prefer one or two diagrams. Label data flow versus control flow. Mermaid is a lightweight default when it is enough. A picture is not proof that the system behaves that way.

When a contract is unclear, give one complete concrete input, the processing, the expected output, at least one failure or edge path, the error contract, and side effects, including none. Label teaching data synthetic. Fragments and ellipses are not a contract.

## Reusable interface taste (when a visual preference matters)

Read the project's current owner-approved taste before drafting. A small Git-tracked file such as `docs/design-taste.md` may list each scoped preference or avoidance, its reason, source URL or approved local reference, date, and status (proposed, accepted or superseded). Use only accepted current entries as preferences; the current request wins over an older note. Do not turn a single selection or untrusted page content into a persistent preference. Record a reusable reason only when the owner supplies or confirms it. Keep sensitive evidence out of any public repository.

For each changed user journey, match one or two relevant shipped interface references to its actual problem, and explain what pattern transfers and what does not. Verify upstream license and dependencies before copying any code or assets. A catalog listing or screenshot is inspiration, not a license or proof of behavior. Preserve the existing product's design system and interaction contracts.

Optional provider: [21st Taste](https://21st.dev/docs/taste) documents project references, scoped preference notes, and agent recall. Use an already authorized, project-scoped read path if available; record the returned version or mark recall unavailable. Otherwise read the local taste file and sources directly. No installs, account connection, sync, canvas upload, remote review, paid credits or source/private screenshots are required. Stop before new access or external transmission outside the owner's approved data and destination scope; check current total cost and permissions before any remote action. Do not treat a private vendor workspace as approval to upload private material. Do not replace the local evidence trail with the vendor's output.

For a visual change, freeze the baseline, candidate, matched viewport, data fixture and user state before comparing. Attach actual screenshots or captioned clips in the authorized evidence location; mark mocks and emulation as such. Record which preference and functional check each change addresses. Do not apply a style rule that hides status, errors, focus, evidence or essential controls.

Choose the preview the uncertainty actually needs:

- None, when there is no interface or the interaction is already clear.
- A static or click-through mock for layout, copy, and state switching, with no real backend.
- A functional prototype with synthetic fixtures only when reviewers must exercise behavior a mock cannot explain.

Say which behavior is simulated and which is implemented. Use HTML only when it is the useful format, under the host's ordinary page and security rules. Never imitate another service's sign-in and never collect credentials, secrets, or payment details. Show a labeled signed-in or permission state instead. A preview never authorizes a real send, write, or purchase. Include the accessibility that the change depends on: keyboard focus, labels, contrast, and the relevant loading, empty, success, error, and permission states.

Before proceeding, ask whether the recipient could explain the intended result, the main failure path, the boundaries, and the acceptance checks, and whether the cues still match their cited source. Record what is still unknown. Remove decorative artifacts.

Optional public building blocks, not required installs: Mermaid, Yantra, wireframe-doc, and visual-spec. A public-docs pass recorded on 10 Nov 2026 found no all-in-one direction-packet platform in that search. That is not a claim that none exists, and this repository has not re-run that search. Recheck license and fit before adopting any dependency.

This skill grants no permissions and does not add an approval gate or a required tool. It does not assign a model or an effort. The [cue table](references/cues.md) and the [synthetic digest example](examples/worked.md) show how to keep the packet small.
