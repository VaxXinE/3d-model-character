"""Fail closed unless both canonical master assets match the identity lock."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    'assets/master/arya-c04.png': ('b29afc940ef9886396f34100278a94fde47243e2c6a213e6f73ad1f6a62194bf', 2300785),
    'assets/master/arya-r3-sheet.png': ('83fab3fb654a1a7c0171c864fb2a701357670a17967a76c9d1c9e7f812b78519', 2277476),
}

def verify(root):
    errors = []
    try:
        manifest = json.loads((root / 'assets/identity-lock.json').read_text(encoding='utf-8'))
        rows = manifest['assets']
        actual = {r['path']: (r['sha256'], r['bytes']) for r in rows}
        if len(rows) != len(EXPECTED) or actual != EXPECTED or manifest['baseline'] != 'C04 + R3':
            return ['Manifest does not match the locked baseline.']
        for name, (digest, size) in EXPECTED.items():
            file = root / name
            if not file.is_file() or not file.resolve().is_relative_to(root.resolve()):
                errors.append(f'Missing or unsafe path: {name}')
                continue
            if file.stat().st_size != size or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
                errors.append(f'Integrity mismatch: {name}')
    except (OSError, ValueError, KeyError, TypeError) as exc:
        errors.append(f'Invalid archive: {exc}')
    return errors

if __name__ == '__main__':
    errors = verify(ROOT)
    print('\n'.join(errors) if errors else 'PASS: C04 and R3 master bytes verified.')
    sys.exit(bool(errors))
