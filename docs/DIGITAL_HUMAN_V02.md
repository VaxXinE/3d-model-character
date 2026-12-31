# V0.2-AI — Photorealistic pivot
Status: C01 static image candidate, not approved. No trained avatar or motion renderer.
V0.1 rejected by owner: all ten criteria 1/10 (mean 1.0/10). Original procedural 3D visual approach is retired as the primary candidate, not deleted from history or main. Existing legacy source remains for rollback, not loaded by the V0.2 page.
## Actual output
Original fictional adult Indonesian presenter C01 generated with ChatGPT image generation in the review conversation. No source person's face or corporate logo intentionally copied. Original PNG 1056×1408 remains in conversation; mobile derivative WebP 320×427, 5010 bytes, Git blob e6b325e506b5418d9a4902a497fc5857cfbc012a. This mobile image is lossy and not a master-quality asset. Do not treat it as sufficient for fine skin detail or training. No API billing or paid service initiated.
## Research & selection
- Identity generation: https://github.com/black-forest-labs/flux/blob/main/model_cards/FLUX.1-schnell.md (Apache 2.0, candidate for repeatable local generation; compute not benchmarked).
- Facial motion: https://github.com/KlingAIResearch/LivePortrait (portrait + driving video; Apple Silicon MPS support documented, full body/hand behavior not guaranteed; commercial use requires resolving InsightFace model restrictions, see https://github.com/KlingAIResearch/LivePortrait/issues/193).
- Audio-conditioned lip sync: https://github.com/TMElyralab/MuseTalk (candidate; original implementation GPU-oriented, dependency and weight licenses must be independently checked).
- Body/hand motion: https://github.com/Wan-Video/Wan2.2 (Animate image + driving video; high hardware demands); https://github.com/Tencent-Hunyuan/HunyuanVideo-Avatar (audio-driven video, official minimum 24GB NVIDIA VRAM for stated workload; custom license and territory limits). Do not install or execute these before pinned dependency and license audit. MLX ports are candidates only, no verified Mac runtime.
## Architecture
Approved identity image > licensed driving motion or audio-conditioned motion > lip sync if needed > audio/video mux + captions > visual QC > static browser review. GitHub Pages only serves finished media and review UI, never model inference. No fake talking animation, no third-party scripts in the V0.2 page.
## Acceptance
Review the still: face, skin, eyes, lips and jaw, hair, static expression, visible hands, outfit/body within frame, professionalism, realism. Proposed threshold >=8 each and >=9 overall realism; unassessed criteria remain null. No identity lock without owner approval. A still cannot establish teeth, motion, voice, lip sync, full body, or cross-video consistency. For next stage: high resolution reference, motion test 5–10 seconds, same identity, natural blinks, no warping/extra digits, Indonesian voice and alignment. Hardware cost/Rp0 feasibility and licensing must be tested before production.
## Run
Open GitHub Pages root or review.html. Works without WebGL and CDN. Export review JSON or copy text. Browser smoke test on actual phone and deployment propagation not yet verified. Main must remain unchanged.
