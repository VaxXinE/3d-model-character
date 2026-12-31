# Arya V0.2.1-R1 — Identity correction
Status: C04 approved by owner; layout of earlier six-panel sheet approved but owner observed facial identity drift. Earlier sheet is not an approved identity reference. C03 visual review was 9/10 on all 15 criteria; requested a modest reduction of chest fullness. C04 revised still subsequently received explicit owner approval. No numeric score was supplied for C04.

## Implementation
The original C04 image remains unchanged. R1 uses the approved visual identity as the target for AI generation of six views; the generated frontal tile was replaced by a crop from actual C04 pixels (top square, resized), leaving five generated tiles. This fixes the frontal anchor, not the identity in every synthesized view. No trained identity embedding, 3D reconstruction, or automated biometric similarity benchmark was performed. Generated angles may still drift. C04 remains the authority over the sheet.

## Review
Compare each generated angle against the C04 reference: facial width, cheek volume, eye spacing and shape, nose, lips, jaw/chin, hairline, complexion, body silhouette and the C03 microdetail standard. Inspect visible teeth in the smile separately; no temporal conclusion from stills. Proposed gate: every generated view >=9/10 for identity, overall realism >=9/10, no critical identity or anatomy errors, owner approval of corrected sheet. Full body, dynamic expression, mouth movement, voice, lip sync and cross-video consistency remain untested.

## Provenance and limitations
See assets/arya-v021-r1-manifest.json for SHA-256 of full-resolution originals and Git blob SHA of the previews. Full-resolution files remain in conversation; only lossy WebP derivatives are in GitHub (C04 240x320; R1 480x320). These thumbnails are for convenient mobile comparison, not final microtexture assessment or training. Full master archival to repository remains outstanding. GitHub Pages UI uses only local static assets; comparison enlarges existing thumbnail pixels. No paid service initiated. Main and C03 feature branch must remain unchanged. Live browser rendering not independently verified.

## Next gate
After owner confirms five candidate views, retain the original high-resolution C04 and validated references, then benchmark motion on a short clip with fixed identity. Do not use new generated portraits as replacement canonical identity. If drift persists, evaluate identity-conditioned generation with licensed models before proceeding.