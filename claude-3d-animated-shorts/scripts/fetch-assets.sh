#!/usr/bin/env bash
# Downloads the third-party files this repo does not ship (their own licenses apply):
#  - Xbot.glb (Mixamo rig from the three.js examples) -> the skeleton every character is built on
#  - Horse.glb (three.js examples) -> only for the ?chase=1 demo
#  - Anton + Inter Black fonts (SIL OFL) -> captions and cards
set -euo pipefail
cd "$(dirname "$0")/../engine"
# Pinned GitHub blobs work without raw.githubusercontent.com. Verify before replacing a file.
fetch() {
    local dest=$1 repo=$2 blob=$3
    mkdir -p "$(dirname "$dest")"
    if [[ -f "$dest" && $(git hash-object "$dest") == "$blob" ]]; then return; fi
    # unauthenticated api.github.com is rate limited per runner IP (403 after a few dozen jobs);
    # the workflow passes a token, and a desktop that has `gh` can fall back to it
    local auth=()
    if [[ -n ${GITHUB_TOKEN:-} ]]; then auth=(-H "Authorization: Bearer $GITHUB_TOKEN")
    elif command -v gh >/dev/null 2>&1 && [[ -z ${CI:-} ]]; then auth=(-H "Authorization: Bearer $(gh auth token)")
    fi
    curl -fsS --retry 3 --retry-delay 5 --max-time 90 "${auth[@]}" -H 'Accept: application/vnd.github.raw+json' \
        "https://api.github.com/repos/$repo/git/blobs/$blob" -o "$dest.part"
    if [[ $(git hash-object "$dest.part") != "$blob" ]]; then
        echo "Unexpected contents for $dest" >&2
        exit 1
    fi
    mv "$dest.part" "$dest"
}
# three.js r170, Google Fonts Anton-Regular, Inter v3.19
fetch assets/rigs/Xbot.glb   mrdoob/three.js 3805d73e7c9cecef16f69dd0b0f1ce649f69c653
fetch assets/horse/Horse.glb mrdoob/three.js 66fb3026932bdd2faf2956e73c708186dd0e63aa
fetch film/Anton.ttf         google/fonts    4d65707db9d8663ccfa99cd28cd3a4e0025be178
fetch film/Inter-Black.otf   rsms/inter      8e18e362ba5bbb81bc1b5f5cdd5d66b49965bd52
echo "Core assets verified."

# The default office uses the bundled furniture. Only fetch the scans on request.
[[ ${1:-} == --polyhaven ]] || exit 0

# Poly Haven CC0 office props (1k glTF) used by the office set
python3 - <<'PY'
import json, os, urllib.request
UA = {'User-Agent': 'claude-3d-animated-shorts/1.0'}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
ids = ['metal_office_desk','modern_arm_chair_01','classic_laptop','office_notepads','clipboard','desk_lamp_arm_01','potted_plant_01','potted_plant_02','potted_plant_04','pachira_aquatica_01','drawer_cabinet','Shelf_01','book_encyclopedia_set_01','hanging_picture_frame_01','hanging_picture_frame_02','CoffeeCart_01','mounted_fluorescent_lights','modern_ceiling_lamp_01','sofa_02','modern_coffee_table_01','side_table_01','mid_century_lounge_chair','ceiling_fan','fire_alarm','projector_screen','alarm_clock_01','ceramic_vase_01','painted_wooden_shelves']
base = 'assets/props/polyhaven'
for i in ids:
    g = json.loads(get(f'https://api.polyhaven.com/files/{i}'))['gltf']['1k']['gltf']; os.makedirs(f'{base}/{i}', exist_ok=True)
    open(f'{base}/{i}/{i}.gltf', 'wb').write(get(g['url']))
    for rel, v in g.get('include', {}).items():
        p = os.path.join(base, i, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(get(v['url']))
print('poly haven ok')
PY
