# V0.3-E01/E02 — local human motion adapter

Status: E01 initial source/config/license audit completed; E02 adapter implemented, inference not validated. No paid API, no model installation or download performed. C04, R3 and M02 remain approved; no main merge. No M03 video exists from this engine.

## Audit
Upstream pinned code d5361f4806c14fe2051eecb1dd5a89930f46db0d, MIT license (copy in docs/licenses/). README, pyproject, run.py, runtime_assets.py, default configuration and selected face-analysis/pipeline code inspected. The human config uses OpenCV seeds + MLX landmarks; no InsightFace detector is selected. Upstream defaults also reference animal and JoyVASA weights including a pickle; Arya config retains only human model entries and required crop/infer sections. Eight NPZ files only. HF candidate pin 9c6a887c659e0e5e5cae799ac8a9f867b8a93edd has MIT model card, human weights advertised; actual file availability and compatibility not verified. Converted weights inherit upstream terms; per-file origins (especially landmarks), all dependency licenses and security vulnerabilities still need audit before commercial use. No untrusted pickle inputs, audio/text modes, camera or public server. No claim of sandboxed network isolation: HF offline mode and no sync prevent intended runtime downloads, but third-party code can still access local machine/network. Use separate user environment and reviewed dependencies, not sensitive workstation data. Model hashes recorded at runtime, not authenticated against upstream expected digests. Upstream lockfile exists but transitive vulnerability scan and full source review outstanding.

## One-time setup (Apple Silicon Mac)
Requires native arm64 Node 18+, Python 3.11+, Git, uv, FFmpeg/ffprobe. Install missing tools via trusted existing package manager (e.g. Homebrew: brew install node uv ffmpeg). Check installed versions. Use a new engine directory; do not overwrite an existing clone. Run from repo root:
```sh
git clone https://github.com/ivanfioravanti/fasterliveportrait-mlx.git "$HOME/arya-fasterliveportrait-mlx"
git -C "$HOME/arya-fasterliveportrait-mlx" checkout --detach d5361f4806c14fe2051eecb1dd5a89930f46db0d
cd "$HOME/arya-fasterliveportrait-mlx"
uv sync --locked --no-dev --python 3.11
.venv/bin/python -c 'from huggingface_hub import snapshot_download; snapshot_download(repo_id="ivanfioravanti/FasterLivePortrait-MLX-weights", revision="9c6a887c659e0e5e5cae799ac8a9f867b8a93edd", allow_patterns=["liveportrait_mlx/*.npz"], local_dir="checkpoints")'
```
Review the pinned lock and source before installation. No curl-pipe-shell or sudo. If the candidate weights fail to load, stop and inspect compatibility; do not silently switch revisions.

Restore the original approved PNGs from verified Arya_V022_Master_Identity_Backup.zip to assets/master/ inside the Arya repo; do not use WebP. Master files not committed, ignored by Git to avoid unintended public exposure. Existing ZIP is not re-created here. Record a 5s driver on phone: one consenting adult (self-recorded recommended), stationary camera, frontal start, slow 10–15° turn toward subject left, hold, return, no speaking. Keep local; do not use third-party footage without rights. No driver included.

From Arya repo root:
```sh
node --test tools/arya_motion.test.cjs
node tools/arya_motion.cjs doctor --engine "$HOME/arya-fasterliveportrait-mlx"
node tools/arya_motion.cjs render --engine "$HOME/arya-fasterliveportrait-mlx" --driver "$HOME/Movies/arya-m03-driver.mp4" --research-only
```
Doctor checks native macOS ARM, locked assets and M02 approval, exact upstream commit/clean tracked files, tools, Python architecture and local human weights. It does not prove weights are safe or inference works. Render requires explicit research-only and local driver, validates duration/size, normalizes silent 24fps, runs upstream CLI with human config and quality profile, selects only new original-space output, transcodes H264, decodes fully with FFmpeg, checks duration/codec/audio, verifies master again, writes video + report in ignored build/arya-motion/m03-* directory. No automatic upload. If a prior interrupted job leaves .arya-benchmark-lock, confirm no process active before removing empty lock manually. Upstream may save driver motion pickle locally; never publish/reuse untrusted pickles. GitHub Pages remains static reviewer only.

## Tests
Ten pure helper cases executed in JS runtime with stubbed imports (argument parsing, research gate, media validation and argv integrity). Node test suite supplied; actual Node process, FFmpeg calls, filesystem, Mac inference, config runtime compatibility, GPU memory and video quality not tested here. M03 gate remains 8 criteria >=9/10 and owner approval after playback. Next E03: authorized driver library; E04: measurable head yaw and temporal QC, before M03 acceptance. Do not claim engine production-ready.
