#!/usr/bin/env bash
# Подготовка: шрифты, модель Kokoro, пакеты. bash tools/who/setup.sh <WORK>
set -euo pipefail
W="${1:?рабочая папка}"; mkdir -p "$W/fonts" "$W/models"; cd "$W/fonts"; G=https://raw.githubusercontent.com/google/fonts/main/ofl
[ -s Atk.ttf ] || curl -sfL -o Atk.ttf "$G/atkinsonhyperlegiblenext/AtkinsonHyperlegibleNext%5Bwght%5D.ttf"
[ -s Fraunces.ttf ] || curl -sfL -o Fraunces.ttf "$G/fraunces/Fraunces%5BSOFT,WONK,opsz,wght%5D.ttf"
cd "$W/models"; R=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s kokoro-v1.0.onnx ] || curl -sfL -o kokoro-v1.0.onnx "$R/kokoro-v1.0.onnx"
[ -s voices-v1.0.bin ] || curl -sfL -o voices-v1.0.bin "$R/voices-v1.0.bin"
pip install -q --break-system-packages kokoro-onnx onnx onnxruntime soundfile scipy numpy opencv-python-headless shapely playwright 2>&1 | grep -v WARNING || true
python3 -c "from playwright.sync_api import sync_playwright as s;p=s().start();b=p.chromium.launch();b.close();p.stop()" 2>/dev/null || python3 -m playwright install chromium
ls -la "$W/fonts" "$W/models" | tail -n +2; command -v ffmpeg gcc
