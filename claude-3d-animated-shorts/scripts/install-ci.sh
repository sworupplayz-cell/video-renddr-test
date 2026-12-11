#!/usr/bin/env bash
# CI install: the same result as scripts/setup.sh, but as separate retryable stages so one flaky
# download does not cost a whole chunk job, and cached stages are skipped entirely.
#   assets  : four pinned files (rig, fonts) via the GitHub API
#   python  : .venv with Pillow + a local ffmpeg
#   npm     : engine/node_modules from the lockfile
#   browser : Chromium + SwiftShader from @sparticuz/chromium
set -euo pipefail
cd "$(dirname "$0")/.."

# CI logs are not always retrievable, so a failure also emits a workflow annotation with the
# end of the output: `gh api .../check-runs/<id>/annotations` then shows what went wrong.
LOG=$(mktemp)
note() {  # note <message>
    printf '%s\n' "$1" >&2
    if [ -n "${GITHUB_ACTIONS:-}" ]; then
        echo "::error title=engine install::$(printf '%s' "$1" | tr '\n' ' ' | cut -c1-3000)"
    fi
}

ok() {  # retry a command a few times with a growing pause
    local a
    for a in 1 2 3 4; do
        if "$@" 2>&1 | tee "$LOG"; then
            return 0
        fi
        note "attempt $a failed: $* | $(tail -c 1500 "$LOG")"
        sleep $((a * 10))
    done
    return 1
}

# ---- assets -----------------------------------------------------------------------------------
missing=0
for p in engine/assets/rigs/Xbot.glb engine/assets/horse/Horse.glb engine/film/Anton.ttf engine/film/Inter-Black.otf; do
    [ -s "$p" ] || missing=1
done
if [ "$missing" = 1 ]; then
    ok bash scripts/fetch-assets.sh
fi

# ---- python + ffmpeg --------------------------------------------------------------------------
if [ ! -x .venv/bin/ffmpeg ]; then
    [ -d .venv ] || python3 -m venv .venv
    ok .venv/bin/python -m pip install --disable-pip-version-check --only-binary=:all: \
        Pillow==13.0.0 imageio-ffmpeg==0.8.2
    ln -sf "$(.venv/bin/python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" .venv/bin/ffmpeg
fi
mkdir -p .cache/bin
ln -sf "$PWD/.venv/bin/ffmpeg" .cache/bin/ffmpeg
ln -sf "$PWD/scripts/ffprobe-shim.sh" .cache/bin/ffprobe

# ---- npm tree ---------------------------------------------------------------------------------
if [ ! -d engine/node_modules/puppeteer-core ]; then
    if [ -x /usr/bin/google-chrome ] || [ -x /usr/bin/chromium ]; then
        ok npm ci --prefix engine --omit=dev --ignore-scripts --no-audit --no-fund
    else
        ok npm ci --prefix engine --include=dev --ignore-scripts --no-audit --no-fund
    fi
fi

# ---- chromium + software GL --------------------------------------------------------------------
browser=.cache/chromium
if [ ! -x "$browser/chromium" ] || [ ! -d "$browser/swiftshader" ]; then
    mkdir -p "$browser"
    unpack() {  # brotli-compressed tar inside @sparticuz/chromium
        node -e 'require("fs").createReadStream(process.argv[1]).pipe(require("zlib").createBrotliDecompress()).pipe(process.stdout)' \
            "engine/node_modules/@sparticuz/chromium/bin/$1.br"
    }
    for bundle in al2023 swiftshader fonts; do
        ok bash -c "node -e 'require(\"fs\").createReadStream(\"engine/node_modules/@sparticuz/chromium/bin/$bundle.tar.br\").pipe(require(\"zlib\").createBrotliDecompress()).pipe(process.stdout)' | tar -xf - -C $browser"
    done
    # the serverless font configuration expects fonts next to the binary
    printf '%s\n' '<fontconfig><dir prefix="relative">fonts</dir><cachedir prefix="xdg">fontconfig</cachedir></fontconfig>' > "$browser/fonts.conf"
    unpack chromium > "$browser/chromium.part"
    chmod +x "$browser/chromium.part"
    mv "$browser/chromium.part" "$browser/chromium"
    LD_LIBRARY_PATH="$PWD/$browser/lib" "$browser/chromium" --version
fi

echo "engine ready: $browser/chromium"
