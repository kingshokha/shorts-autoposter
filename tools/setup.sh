#!/usr/bin/env bash
# Подготовка рабочей папки: шрифты, модель Kokoro, python-пакеты.
# Использование: bash tools/setup.sh <WORK>
set -euo pipefail
WORK="${1:?укажи рабочую папку}"
mkdir -p "$WORK"/{fonts,models,audio,photos/dl,photos/sq,work,out}
cd "$WORK/fonts"
G=https://raw.githubusercontent.com/google/fonts/main/ofl
[ -s Figtree.ttf ]   || curl -sfL -o Figtree.ttf   "$G/figtree/Figtree%5Bwght%5D.ttf"
[ -s LilitaOne.ttf ] || curl -sfL -o LilitaOne.ttf "$G/lilitaone/LilitaOne-Regular.ttf"
[ -s NotoSans.ttf ]  || curl -sfL -o NotoSans.ttf  "$G/notosans/NotoSans%5Bwdth,wght%5D.ttf"
cd "$WORK/models"
R=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -s kokoro-v1.0.onnx ] || curl -sfL -o kokoro-v1.0.onnx "$R/kokoro-v1.0.onnx"
[ -s voices-v1.0.bin ]  || curl -sfL -o voices-v1.0.bin  "$R/voices-v1.0.bin"
pip install -q kokoro-onnx soundfile scipy pillow numpy --break-system-packages 2>&1 | grep -v WARNING || true
file "$WORK"/fonts/*.ttf
ls -la "$WORK/models"
