# Arya Digital Human Engine — V0.1

Status: implementation candidate, pending local browser test and owner visual approval.
Baseline: b5aadc63c5ff7a14671a11034d7423331998ded3 (main).
Target: fictional adult Indonesian virtual presenter, photorealistic, consistent identity, vertical 9:16 initially. No real person's identity or company branding copied from the reference. No paid API, subscription, or cloud deployment authorized.

## Run the visual review

From the repository root on the development branch:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open http://127.0.0.1:8000/review.html in a WebGL2-capable browser. Keep internet access for the existing three.js/font CDN. The original viewer remains at /index.html. The separate review page uses the same-origin viewer and existing window.ARYA interface; it adds eight camera/pose/expression presets, PNG capture and a ten-criterion review JSON. Snapshots use the current canvas resolution, not guaranteed 1080p. No microphone or uploads. Ratings remain in memory until exported; empty ratings are null. Export before reloading. A snapshot is not evidence of consistent motion.

## Acceptance gate

1. Existing main model, build scripts, viewer and assets remain unchanged.
2. Browser smoke test: model loads; eight presets work; manual viewer controls remain usable; PNG opens; JSON includes the baseline SHA, all ten ratings and notes. Verify on the owner's Mac.
3. Inspect front, both three-quarter angles, side, neutral/smile/serious, presenter and full-body. Check identity, eyes, lips/teeth, skin, hair, hands, body/clothes, expression and professional appearance.
4. Proposed visual pass: all ten criteria >= 8/10, realism >= 9/10, no blocking anatomy or identity defects; owner may adjust thresholds. Only explicit owner approval locks a design. Scores alone do not establish photorealism or permission.
5. Preserve approved renders and review evidence, with provenance and asset licenses; do not publish private reference photos to this public repo.
6. No merge to main before approval. No claim of quality parity before review.

## Technical findings

README documents approximately 213k triangles, 55 bones, 17 blendshapes, 8 expressions; binary GLB counts are not independently inspected. app.js implements IK, procedural idle, blink, gaze, face targets, lighting, camera and capture. Original capture UI depends on Claude download integration; V0.1 adds local PNG only. No audio-driven visemes, voice, audio mux, real-time phoneme alignment, or end-to-end production system exists yet. Current procedural hair and skin are realism risks. Existing dependencies are unpinned Python packages and a versioned CDN import; audit reproducibility, licenses (including model weights), and dependency integrity before adding engines. Do not execute third-party setup scripts without review.

## Development plan (proposed)

| Gate | Deliverable | Verification |
| --- | --- | --- |
| V0.1 | Baseline review and identity lock | Owner-approved views and report |
| V0.2 | Skin, eyes, hair, teeth and clothing realism | Controlled lighting and closeups; compare original |
| V0.3 | Local audio input, Indonesian voice and lip-sync benchmark | Silence, plosives, vowels, consonants, drift, no clipping |
| V0.4 | Natural blink, gaze, head and posture | 15–30 second test across multiple emotions |
| V0.5 | Hands, gestures and presenter composition | No intersection or extra digits; review at frame level |
| V0.6 | Character consistency / hybrid renderer decision | Same identity in at least three scenes |
| V0.7 | Virtual studio and framing | 9:16 and 16:9 staging |
| V0.8 | Script-to-video, captions, audio mux | Repeatable offline/local jobs, deterministic inputs where possible |
| V0.9 | QA, license, performance, security | Regression and real-device tests |
| V1.0 | Production release | Explicit sign-off |

3D-only is the initial candidate because the existing model is reusable and controllable. If the realism gate fails after proportionate refinements, test photo-driven/hybrid approaches using a fictional approved reference, identity/temporal checks and a local-hardware benchmark. LivePortrait, MuseTalk/MLX and similar approaches are evaluation candidates only, not installed or validated. Avoid a silent downgrade in realism to preserve a particular technology. No cloning a real person's face or voice without appropriate authorization.

## Current verification limits

GitHub file changes can be verified via commit comparison. Browser rendering, visual quality, screenshot output, device performance and GLB contents require local testing. This is not a finished character or video generator. No paid service used during this implementation; existing hardware, electricity and connectivity remain outside the zero-additional-spend target.
