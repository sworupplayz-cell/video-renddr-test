#!/usr/bin/env python3
"""Stage/restore binary data as unreferenced GitHub blobs (no large Git commits).

This mirrors the repository's prior delivery pattern: split files into chunks,
create Git blobs via the GitHub API, and keep only a small SHA manifest in Git.
The blobs are unreferenced and not a permanent private store; do not use them
for secrets or for material that must never leave the user's account.
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

CHUNK = 8 * 1024 * 1024
REPO = os.environ.get('GITHUB_REPOSITORY', 'sworupplayz-cell/video-renddr-test')


def gh(args: list[str], data: bytes | None = None) -> bytes:
    proc = subprocess.run(['gh', 'api', *args], input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode:
        raise RuntimeError(proc.stderr.decode(errors='replace').strip())
    return proc.stdout


def sha1_blob(data: bytes) -> str:
    return hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def stage(path: Path, manifest: Path) -> None:
    data = path.read_bytes()
    chunks = []
    for index, start in enumerate(range(0, len(data), CHUNK)):
        block = data[start:start + CHUNK]
        payload = json.dumps({'encoding': 'base64', 'content': base64.b64encode(block).decode()}).encode()
        sha = gh(['-X', 'POST', f'repos/{REPO}/git/blobs', '--input', '-', '--jq', '.sha'], payload).decode().strip()
        if sha != sha1_blob(block):
            raise RuntimeError(f'GitHub returned an unexpected blob SHA for chunk {index}')
        chunks.append({'sha': sha, 'size': len(block), 'sha256': hashlib.sha256(block).hexdigest()})
        print(f'chunk {index:02d}: {len(block):,} bytes {sha}')
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({'file': path.name, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'chunks': chunks}, indent=2) + '\n')
    print(f'manifest: {manifest}')


def restore(manifest: Path, output: Path) -> None:
    meta = json.loads(manifest.read_text())
    output.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    with output.open('wb') as f:
        for index, chunk in enumerate(meta['chunks']):
            encoded = gh([f'repos/{REPO}/git/blobs/{chunk["sha"]}', '--jq', '.content'])
            block = base64.b64decode(b''.join(encoded.split()))
            if len(block) != chunk['size'] or hashlib.sha256(block).hexdigest() != chunk['sha256'] or sha1_blob(block) != chunk['sha']:
                raise RuntimeError(f'Integrity check failed for chunk {index}')
            f.write(block)
            h.update(block)
            print(f'restored chunk {index:02d}: {len(block):,} bytes')
    if output.stat().st_size != meta['size'] or h.hexdigest() != meta['sha256']:
        raise RuntimeError('Whole-file integrity check failed')
    print(f'restored: {output} ({output.stat().st_size:,} bytes)')


def main() -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('stage'); s.add_argument('path', type=Path); s.add_argument('manifest', type=Path)
    r = sub.add_parser('restore'); r.add_argument('manifest', type=Path); r.add_argument('output', type=Path)
    args = p.parse_args()
    if args.cmd == 'stage': stage(args.path, args.manifest)
    else: restore(args.manifest, args.output)


if __name__ == '__main__':
    main()
