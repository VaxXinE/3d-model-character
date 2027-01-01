#!/usr/bin/env python3
"""Prepare the exact owner-supplied V02 Putri sample; no voice cloning."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import wave

SOURCE_SHA = 'a3c3fc6137cdb0c0f9893fce2370a27e25582fdf122436d2562ea6d2f026bd7b'
DURATION = 10.44


def prepare(source, out):
    source, out = Path(source), Path(out)
    if source.stat().st_size != 250605 or hashlib.sha256(source.read_bytes()).hexdigest() != SOURCE_SHA:
        raise ValueError('Source does not match the V02 Putri reference')
    out.mkdir(parents=True, exist_ok=False)
    for name, rate, filters in [('Arya_V02_Putri_Master.wav', 48000, []),
                                ('Arya_V02_Putri_LipSync.wav', 16000, ['-af', 'volume=-3dB'])]:
        target = out / name
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-n', '-i', str(source),
                        '-map', '0:a:0', '-map_metadata', '-1', *filters,
                        '-c:a', 'pcm_s16le', '-ar', str(rate), '-ac', '1', str(target)],
                       check=True, timeout=30)
        with wave.open(str(target), 'rb') as audio:
            if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate(), audio.getcomptype()) != (1, 2, rate, 'NONE'):
                raise ValueError('Unexpected audio format')
            if audio.getnframes() != round(DURATION * rate):
                raise ValueError('Unexpected audio duration')
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', str(target), '-f', 'null', '-'],
                       check=True, timeout=30)
        print(name, hashlib.sha256(target.read_bytes()).hexdigest())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('out', type=Path, help='new output directory')
    args = parser.parse_args()
    prepare(args.source, args.out)
