# V0.4-V01 — Offline audio fixture
Pre-development backup: Arya_Backup_V04_MVV_T01_20270101.zip (SHA256 f3a7b6f23adafdbfabfd9b2c32b3dbadf2a3fbb1c6439a7de128560859b30b16), verified locally, with canonical assets and source recovery metadata. Full source archive is separately hosted at the pinned T01 commit, not embedded in backup. M01/M02/T01 video binaries and model weights not archived. No production voice approval.
 
A genuine offline WAV was generated using eSpeak 1.48.15, Indonesian id+f3, speed 145, pitch 52. FFmpeg 7.1.5 converted to mono PCM16 16 kHz with -3 dB gain. Actual duration 4.7266 s, peak -7.18 dBFS, RMS -23.46 dBFS. Full decode succeeded. Actual local tests: reject silence, clipping, too-short audio and wrong sample rate; accept real fixture. Source and report hashes checked against local files. These technical checks do not establish pronunciation or naturalness. eSpeak synthetic quality is for pipeline testing, not permanent Arya voice. WAV delivered separately in chat, not committed to GitHub.

From the repo root on a machine with Python 3, eSpeak and FFmpeg installed:
`python3 tools/voice_fixture.py --generate build/arya-v01`
For a future licensed natural voice in mono 16 kHz PCM16 WAV:
`python3 tools/voice_fixture.py --inspect path/to/voice.wav`
Output directory must be new. No network or paid API used; no C04, R3, M02 or T01 modifications. This fixture provides an actual audio input for future L01 research; neural lip sync and natural Indonesian voice remain unvalidated. No new talking video and no main or gh-pages merge. 
