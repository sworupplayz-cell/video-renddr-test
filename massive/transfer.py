"""Bridge an Actions export to a Drive uploader that can only reach api.github.com.

Used only on a trusted push. Unlike adding a render to the repo or publishing a
release, these temporary unreferenced blobs have no tag, branch or commit. GitHub
can garbage-collect them. The durable copies are the artifact and the Drive file.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

BLOCK = 7 * 1024 ** 2
PREFIX = 'Chess transfer: '


def api(endpoint, data=None):
    cmd = ['gh', 'api', 'repos/{owner}/{repo}/' + endpoint]
    if data is not None:
        cmd += ['--input', '-']
        data = json.dumps(data).encode()
    return json.loads(subprocess.check_output(cmd, input=data))


def stage(file):
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Stage only runs on the CI delivery job')
    sha = hashlib.sha256()
    chunks = []
    with file.open('rb') as stream:
        while buf := stream.read(BLOCK):
            sha.update(buf)
            ref = api('git/blobs', {'encoding': 'base64', 'content': base64.b64encode(buf).decode()})
            chunks.append(ref['sha'])
    message = json.dumps(dict(sha256=sha.hexdigest(), parts=chunks))
    print(f'::notice::{PREFIX}{message}')


def retrieve(job, file):
    if not job.isdecimal():
        raise ValueError('Expected a check-run ID')
    notices = api(f'check-runs/{job}/annotations?per_page=100')
    info, = [json.loads(a['message'][len(PREFIX):]) for a in notices if a['message'].startswith(PREFIX)]
    sha = hashlib.sha256()
    tmp = file.with_name(file.name + '.part')
    with tmp.open('wb') as stream:
        for key in info['parts']:
            if not re.fullmatch('[a-f0-9]{40}', key):
                raise ValueError('Invalid object id')
            block = base64.b64decode(api('git/blobs/' + key)['content'])
            stream.write(block)
            sha.update(block)
    if sha.hexdigest() != info['sha256']:
        raise ValueError('Delivery checksum mismatch')
    tmp.replace(file)
    print(file, file.stat().st_size, sha.hexdigest())


if __name__ == '__main__':
    mode, path = sys.argv[1:]
    if mode == 'stage':
        stage(Path(path))
    else:
        retrieve(mode, Path(path))
