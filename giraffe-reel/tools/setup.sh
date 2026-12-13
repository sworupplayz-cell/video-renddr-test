#!/usr/bin/env bash
# One-time setup inside the runner (or a Colab cell): shared three.js + Playwright Chromium,
# the repo's browser deps, and the project's node_modules link. Needs Node 18+ and ffmpeg.
#
#   bash tools/setup.sh                  # everything (three.js, Chromium, system deps)
#   bash tools/setup.sh --skip-browser   # only three.js + fonts (the audio job needs no browser)
#
# The kit (three.js, Playwright, the voice models) is looked up in this order:
#   giraffe-reel/_kit/kit        a clone made by the workflow or the notebook
#   <repo>/claude-animation-skills/kit   a full checkout of the skills repo next to this one
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"      # giraffe-reel/
REPO="$(cd "$HERE/.." && pwd)"

KIT=""
for c in "$HERE/_kit/kit" "$REPO/claude-animation-skills/kit" "$HERE/kit"; do
  [ -f "$c/package.json" ] && { KIT="$c"; break; }
done
if [ -z "$KIT" ]; then
  echo "the kit is missing: clone it into giraffe-reel/_kit"
  echo "  git clone --depth 1 https://github.com/artemnovitckii/claude-animation-skills.git _kit"
  exit 1
fi
echo "kit: $KIT"

# shared packages: three.js + playwright
if [ ! -d "$KIT/node_modules/playwright" ] || [ ! -d "$KIT/node_modules/three" ]; then
  echo "installing the kit's npm packages (three.js, Playwright)"
  (cd "$KIT" && npm install --no-audit --no-fund --silent)
fi

# the browser itself (skip with --skip-browser: the audio job never renders a frame)
if [ "${1:-}" != "--skip-browser" ]; then
  if ! ls "$HOME"/.cache/ms-playwright/chromium-* >/dev/null 2>&1; then
    echo "installing Playwright's Chromium"
    (cd "$KIT" && npx --yes playwright install chromium)
  fi
  (cd "$KIT" && npx --yes playwright install-deps chromium) || echo "note: system deps were already satisfied"
fi

# the project's own link to the shared node_modules (Playwright resolves its imports through it)
ln -sfn "$KIT/node_modules" "$HERE/node_modules"

# three.js module + the fonts the page loads, copied next to index.html for the static server
mkdir -p "$HERE/vendor/three" "$HERE/fonts"
if [ ! -s "$HERE/vendor/three/three.module.js" ]; then
  cp "$KIT/node_modules/three/build/three.module.js" "$HERE/vendor/three/three.module.js"
fi
if [ ! -s "$HERE/fonts/inter-700-normal.woff2" ]; then
  cp "$KIT/fonts/inter-700-normal.woff2" "$HERE/fonts/" 2>/dev/null \
    || { echo "missing fonts/inter-700-normal.woff2"; exit 1; }
fi
echo "ready: $(node --version), kit at $KIT"
