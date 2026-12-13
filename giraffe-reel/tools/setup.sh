#!/usr/bin/env bash
# One-time setup inside the runner (or a Colab cell): shared three.js + Playwright Chromium,
# the repo's browser deps, and the project's node_modules link. Needs Node 18+ and ffmpeg.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"      # giraffe-reel/
REPO="$(cd "$HERE/.." && pwd)"
KIT="$REPO/claude-animation-skills/kit"

# shared packages: three.js + playwright come from the repo's own kit
if [ ! -d "$KIT/node_modules/playwright" ] || [ ! -d "$KIT/node_modules/three" ]; then
  echo "installing the kit's npm packages (three.js, Playwright)"
  (cd "$KIT" && npm install --no-audit --no-fund --silent)
fi
# the browser itself (skip with --skip-browser: the audio job never renders a frame)
if [ "${1:-}" != "--skip-browser" ]; then
  if [ ! -d "$HOME/.cache/ms-playwright" ] || ! ls "$HOME"/.cache/ms-playwright/chromium-* >/dev/null 2>&1; then
    echo "installing Playwright's Chromium"
    (cd "$KIT" && npx --yes playwright install chromium)
  fi
  (cd "$KIT" && npx --yes playwright install-deps chromium || echo "note: system deps were already satisfied")
fi

# the project's own link to the shared node_modules (Playwright resolves imports through it)
ln -sfn "$KIT/node_modules" "$HERE/node_modules"

# three.js module + the fonts the page loads, copied next to index.html for the static server
mkdir -p "$HERE/vendor"
if [ ! -s "$HERE/vendor/three/three.module.js" ]; then
  cp "$KIT/node_modules/three/build/three.module.js" "$HERE/vendor/three/three.module.js"
fi
cp -n "$KIT/fonts/inter-700-normal.woff2" "$HERE/fonts/" 2>/dev/null || true
if [ ! -s "$HERE/fonts/inter-700-normal.woff2" ]; then
  echo "missing fonts/inter-700-normal.woff2 (copy it from claude-animation-skills/kit/fonts)"
  exit 1
fi
echo "ready: $(node --version), $(du -sh "$KIT/node_modules" | cut -f1) of node_modules linked"
