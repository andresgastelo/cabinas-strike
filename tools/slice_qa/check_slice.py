"""Check a local slice manifest before manual review. Never execute artifact data."""
import csv
import hashlib
import io
from frame_metrics import metrics
import json
import math
from pathlib import Path
import re
import sys


def check(data, root):
    errors = []
    seen = set()
    build = data['build']
    commit = data['commit']
    if not re.fullmatch('[a-f0-9]{40}', commit):
        errors.append('commit')
    for key in ('build', 'machine', 'settings'):
        if not isinstance(data[key], str) or not data[key].strip():
            errors.append(key)

    def artifact(record, label, frames=False):
        if record['build'] != build or record['commit'] != commit:
            errors.append(label + ' revision')
        relative = Path(record['file'])
        if relative.anchor or '..' in relative.parts or ':' in record['file']:
            raise ValueError(label + ' expected local relative file')
        path = (root / record['file']).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file() or not path.stat().st_size:
            raise ValueError(label + ' invalid file')
        with path.open('rb') as stream:
            if frames:
                payload = stream.read()
                digest = hashlib.sha256(payload).hexdigest()
            else:
                digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if digest in seen or digest != record['sha256']:
            errors.append(label + ' duplicate or hash mismatch')
        seen.add(digest)
        if frames:
            return metrics(io.TextIOWrapper(io.BytesIO(payload), encoding='utf-8-sig', newline=''))

    artifact(data['video'], 'video')
    artifact(data['log'], 'log')
    views = data['views']
    if len(views) != 5 or len({v['label'].strip().casefold() for v in views}) != 5:
        errors.append('five distinct views required')
    for i, view in enumerate(views):
        artifact(view, f'view {i}')
        if not view['label'].strip() or not view['reference'].strip() or view['inside'] is not True:
            errors.append(f'view {i} boundary or reference')
    if len(data['runs']) != 3:
        errors.append('three runs required')
    for i, run in enumerate(data['runs']):
        try:
            measured = artifact(run, f'run {i}', frames=True)
        except (ValueError, csv.Error, OverflowError):
            errors.append(f'run {i} invalid frame capture')
            continue
        if run['resolution'] != [1920, 1080] or run['settings'] != data['settings'] or run['machine'] != data['machine']:
            errors.append(f'run {i} configuration')
        for key, floor in [('median', 60), ('low1', 45)]:
            value = run[key]
            if type(value) not in (int, float) or not math.isfinite(value) or value < floor:
                errors.append(f'run {i} {key}')
            elif measured[key] < floor:
                errors.append(f'run {i} measured {key} below target')
            elif abs(measured[key] - value) > 0.005000001:
                errors.append(f'run {i} {key} differs from capture')
    if len(data['playthroughs']) != 10 or any(x is not True for x in data['playthroughs']):
        errors.append('ten successful playthroughs required')
    return errors


if __name__ == '__main__':
    try:
        manifest = Path(sys.argv[1]).resolve(strict=True)
        problems = check(json.loads(manifest.read_text(encoding='utf-8-sig')), manifest.parent)
    except (IndexError, OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, RuntimeError):
        sys.exit('Invalid manifest or unreadable evidence')
    if problems:
        sys.exit('\n'.join(problems))
    print('Ready for manual evidence review only. Graphics remain unlocked.')
