#!/usr/bin/env python3
"""Offline speech test fixture. Not a production voice or neural lip-sync engine."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import subprocess
import tempfile
import wave

TEXT = 'Halo, saya Arya. Senang bisa bertemu dengan Anda.'


def inspect_wav(path):
    """Validate mono 16 kHz PCM16 WAV for a short audio-conditioned benchmark."""
    path = Path(path)
    if not path.is_file() or path.stat().st_size > 2_000_000:
        raise ValueError('Expected a WAV file <= 2 MB')
    with wave.open(str(path), 'rb') as f:
        if (f.getnchannels(), f.getsampwidth(), f.getframerate(), f.getcomptype()) != (1, 2, 16000, 'NONE'):
            raise ValueError('Expected mono 16 kHz PCM16 WAV')
        n = f.getnframes()
        if not 16000 <= n <= 16000 * 10:
            raise ValueError('Expected duration 1–10 seconds')
        data = f.readframes(n)
        if len(data) != 2 * n:
            raise ValueError('Truncated WAV data')
    samples = [s[0] for s in struct.iter_unpack('<h', data)]
    peak = max(abs(s) for s in samples) / 32768
    rms = math.sqrt(sum(s*s for s in samples) / n) / 32768
    if not 0.01 <= rms or peak >= 0.999:
        raise ValueError('Silent/very quiet or clipping audio')
    return {'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'duration_seconds': round(n / 16000, 4),
            'sample_rate_hz': 16000, 'channels': 1, 'codec': 'pcm_s16le',
            'peak_dbfs': round(20 * math.log10(peak), 2), 'rms_dbfs': round(20 * math.log10(rms), 2),
            'status': 'technical_audio_pass_not_voice_approved'}


def generate(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    target = out / 'arya-v01-offline-fixture.wav'
    with tempfile.TemporaryDirectory() as temp:
        raw = Path(temp) / 'raw.wav'
        subprocess.run(['espeak', '-v', 'id+f3', '-s', '145', '-p', '52', '-w', str(raw), TEXT], check=True, timeout=30)
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-n', '-i', str(raw), '-af', 'volume=-3dB',
                        '-ar', '16000', '-ac', '1', '-c:a', 'pcm_s16le', str(target)], check=True, timeout=30)
    report = {'stage': 'V0.4-V01', 'scope': 'offline synthetic technical fixture only', 'text': TEXT,
              'engine': 'eSpeak id+f3', 'speed_wpm': 145, 'pitch': 52, 'metrics': inspect_wav(target),
              'voice_approved': False, 'lip_sync_validated': False, 'main_merge_authorized': False,
              'api_credits_spent': 0}
    (out / 'voice-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--generate', type=Path, help='new output directory')
    g.add_argument('--inspect', type=Path, help='check an existing WAV; no synthesis')
    a = p.parse_args()
    print(json.dumps(generate(a.generate) if a.generate else inspect_wav(a.inspect), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
