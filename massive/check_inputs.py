"""Fail early if any story-critical licensed stock source is missing from this run."""
import json
from pathlib import Path
project=Path('massive'); timeline=json.loads((project/'timeline.json').read_text()); info=json.loads((project/'work/proofs/sources.json').read_text())
required={scene[1] for chapter in timeline['chapters'] for scene in chapter['scenes'] if scene[0]=='video' and scene[1] not in {'hat','park'}}
missing=required-{key for key,value in info.items() if 'error' not in value and (project/'work/stock'/f'{key}.mp4').is_file()}
if missing:raise SystemExit('Missing required stock video(s): '+', '.join(sorted(missing)))
for tag in ('hat','park'):
 if not (project/'assets/shots'/f'{tag}.mp4').is_file():raise SystemExit(f'Missing licensed edited source excerpt: {tag}.mp4')
print('All production media verified:', ', '.join(sorted(required)))
