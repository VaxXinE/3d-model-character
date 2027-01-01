# V0.3-E03 — Motion Library
Candidate implementation, not a motion render or approval. Preserves C04/R3/M02. No paid service used; no main merge.

## Catalog and privacy
Six reusable recording presets, 5-second targets. Only head-left (M03) enabled for registered-driver rendering; others recordable but future render gates closed. Micro-motion preset is a capture plan, not M02 approved video. Head-right is a future variant, not part of current left-turn benchmark. A driver is a local reference clip, not generated Arya footage. No example human footage downloaded; local registry starts empty. Record yourself or a consenting adult with permission for this use. No claims about commercial rights from self-attestation. Keep private footage and manifests under ignored motion-drivers/; never add to public Pages, even if git add -f is possible. Do not record names or consent documents in the public repository.

## CLI (from repo root, Node 18+, FFmpeg/ffprobe)
```sh
node tools/motion_library.cjs catalog
node tools/motion_library.cjs list
node tools/motion_library.cjs register --id head-left-v1 --preset head-left --file "$HOME/Movies/arya-m03-driver.mp4" --rights self-recorded --confirm-rights
node tools/motion_library.cjs verify --id head-left-v1
node tools/arya_motion.cjs render --engine "$HOME/arya-fasterliveportrait-mlx" --motion head-left-v1 --research-only
```
Use --rights permission for another consenting adult's footage only with authorization. Confirmation is explicit attestation, not legal verification. Record one subject, fixed camera, frontal start, 10–15 degree turn to subject left, hold then return. 4.5–5.5 seconds, MP4/MOV/WebM <=100 MiB. Audio may exist in private original; adapter strips it in normalized copy. Registry copies rather than moves original, probes copied bytes and fully decodes video, records SHA256/size/metadata, uses exclusive ID directory, cleans failed registration. Use a new ID for revised footage. No replacement/delete command. Reject symlink registry entries and invalid record paths, hash mismatch, unknown preset, and non-attested rights. Registry does not prove actual pose, single face, identity or motion quality; E04 will measure movement. Manifest is local and not signed; malicious local edits/races and compromised dependencies are out of threat model. Backup private footage securely.

Adapter still supports legacy --driver for E02 compatibility (research only; does not claim registered provenance). New --motion resolves hash-verified file, requires current preset enabled, logs library ID/preset/rights in local report, and checks driver hash after render. Raw driver bypass remains explicit legacy path, not an approval or production route. No animation concatenation yet. E02 setup and master restoration remain prerequisites. No MLX runtime available here. Browser catalog shows plans only; actual library entries never uploaded. 

## Tests and next gate
22 pure helper assertions executed in JS runtime with stub imports; Node filesystem lifecycle tests added (not executed here), including duplicate registration, failure cleanup, tampering, symlinks and gate blocking. FFmpeg integration and actual Mac runtime untested. Next: run node --test tools/arya_motion.test.cjs tools/motion_library.test.cjs on Mac, register authorized driver, E04 pose/temporal QC, then M03 visual acceptance. E03 is implemented but awaiting real-device validation. Production license audit outstanding.
