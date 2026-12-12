"""Ingest the licensed cutaways, validate the decodes and produce edit proxies.

The free Pexels footage is downloaded on demand. Source downloads are never
committed, and are not included in the film delivery.
"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request
import shutil

WORK = Path(__file__).resolve().parent / 'work'
STOCK = WORK / 'stock'
PROOFS = WORK / 'proofs'
# Pexels License: https://www.pexels.com/license/
# key: (Pexels video number, photographer, original page slug)
REEL = {
    'move': (6689582, 'Tima Miroshnichenko', 'people-playing-chess'),
    'pieces': (7688808, 'KoolShooters', 'close-up-view-of-people-playing-chess'),
    'rubber': (5302701, 'Enis Yavuz', 'close-up-video-of-a-tire-tread'),
    'duel': (6689094, 'Tima Miroshnichenko', 'man-and-woman-standing-on-a-giant-chess-board'),
    'lift': (6688627, 'Tima Miroshnichenko', 'man-moving-giant-chess-piece'),
    'classic': (855387, 'Pixabay', 'chess-game'),
    'fall': (7688879, 'KoolShooters', 'chess-pieces-falling-from-a-wooden-table'),
}


def ingest(key):
    number, by, slug = REEL[key]
    target = STOCK / (key + '.mp4')
    url = f'https://videos.pexels.com/video-files/{number}/{number}-hd_1920_1080_25fps.mp4'
    info = dict(credit=by, page=f'https://www.pexels.com/video/{slug}-{number}/')
    try:
        if not target.exists():
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'GiantChessDocumentary/1.0'}), timeout=35) as src, target.with_suffix('.part').open('wb') as f:
                shutil.copyfileobj(src, f)
            target.with_suffix('.part').replace(target)
        stream = json.loads(subprocess.check_output([
            'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
            'stream=width,height,duration,r_frame_rate', '-of', 'json', target]))['streams'][0]
        if stream['width'] < 560 or stream['height'] < 640:
            raise ValueError(stream)
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-threads', '2',
                        '-i', target, '-vf', 'fps=1,scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2,tile=4x4', '-frames:v',
                        '1', '-q:v', '3', PROOFS / (key + '.jpg')], check=True)
        info.update(stream, sha256=hashlib.sha256(target.read_bytes()).hexdigest())
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        target.unlink(missing_ok=True)
        info['error'] = str(error)
        print(f'::notice::{key}: {error}')
    print(key, info, flush=True)
    return key, info


if __name__ == '__main__':
    STOCK.mkdir(parents=True, exist_ok=True)
    PROOFS.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        log = dict(pool.map(ingest, REEL))
    (PROOFS / 'sources.json').write_text(json.dumps(log, indent=2))
