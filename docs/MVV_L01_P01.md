# V0.4-L01-P01 — offline audio-driven research preview

An actual local MP4 was rendered using the canonical C04 and the exact owner-supplied Putri V02 WAVs. This is a procedural amplitude-driven mouth deformation benchmark, NOT neural lip sync, NOT a phoneme/viseme model and NOT production T02. Mouth cavity appears artificial; no realistic teeth, blink, gaze or head motion. The motion quality of M02 has not been carried into this clip. The source image is static except the calibrated mouth ROI. The video audio is AAC encoding of the untrimmed 48 kHz master.

Verified hashes of both audio inputs, C04 and R3. Local tests passed for exact rest frame, five sampled motion strengths outside ROI, silent envelope, bounded 261-frame actual audio envelope, full decode and duration alignment. Video 1086x1448, 25 fps, 261 frames, 10.44 s; audio 10.44 s. No phoneme accuracy or perceptual sync verified. Full perceptual playback and commercial licensing not validated. Runtime could not resolve Hugging Face for model download; no paid calls or inference. Video and audio are delivered privately in chat/ZIP, not committed to this public repo.

Run from the repository with Python 3, NumPy, SciPy, OpenCV and FFmpeg/ffprobe:
`python3 tools/render_l01.py --portrait /path/to/arya-c04.png --drive /path/to/Arya_V02_Putri_LipSync.wav --master /path/to/Arya_V02_Putri_Master.wav --out build/l01-p01`
Output directory must be new. Exact input hashes are mandatory. Retain original sources. This is a one-sample benchmark, not general-purpose engine. Next gate: obtain a legally usable neural audio-driven model and test on authorized hardware before considering T02 approval. C04, R3, M02 and Putri V02 are unchanged. Rp0, no main or gh-pages update.
