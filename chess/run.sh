set -eu
python3 -m venv .venv
.venv/bin/pip install -q numpy pillow opencv-python-headless imageio-ffmpeg
.venv/bin/python render.py "$1"
