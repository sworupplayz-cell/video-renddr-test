#!/usr/bin/env bash
# Workspace-local installation. No global npm packages, browser or Python changes.
set -euo pipefail
cd "$(dirname "$0")/.."

bash scripts/fetch-assets.sh
python3 -m venv .venv
.venv/bin/python -m pip install --disable-pip-version-check --only-binary=:all: \
    Pillow==13.0.0 imageio-ffmpeg==0.8.2
ln -sf "$(.venv/bin/python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" .venv/bin/ffmpeg

# The sibling 16:9 toolkit (see integration/README.md) needs both names on PATH.
mkdir -p .cache/bin
ln -sf "$PWD/.venv/bin/ffmpeg" .cache/bin/ffmpeg
ln -sf "$PWD/scripts/ffprobe-shim.sh" .cache/bin/ffprobe

# A desktop can use its own browser. Minimal Linux workspaces need Chromium,
# the shared NSS libraries and the software WebGL driver from the same package.
if [[ -n ${CHROME:-} || -x /usr/bin/google-chrome || -x /usr/bin/chromium || -x '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' ]]; then
    npm ci --prefix engine --omit=dev --ignore-scripts --no-audit --no-fund
elif [[ $(uname -sm) == 'Linux x86_64' ]]; then
    npm ci --prefix engine --include=dev --ignore-scripts --no-audit --no-fund
    browser=.cache/chromium
    mkdir -p "$browser"
    unpack() {
        node -e 'require("fs").createReadStream(process.argv[1]).pipe(require("zlib").createBrotliDecompress()).pipe(process.stdout)' \
            "engine/node_modules/@sparticuz/chromium/bin/$1.br"
    }
    for bundle in al2023 swiftshader fonts; do
        unpack "$bundle.tar" | tar -xf - -C "$browser"
    done
    # The original serverless font configuration expects fonts in /tmp.
    echo '<fontconfig><dir prefix="relative">fonts</dir><cachedir prefix="xdg">fontconfig</cachedir></fontconfig>' > "$browser/fonts.conf"
    unpack chromium > "$browser/chromium.part"
    chmod +x "$browser/chromium.part"
    mv "$browser/chromium.part" "$browser/chromium"
    LD_LIBRARY_PATH="$PWD/$browser/lib" "$browser/chromium" --version
else
    echo 'Install Chrome or Chromium and set CHROME to the executable path.' >&2
    exit 1
fi
echo 'Ready. Run npm --prefix engine run demo from the 3D shorts folder.'
