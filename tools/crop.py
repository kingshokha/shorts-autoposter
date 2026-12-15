# Квадратная обрезка фото и уменьшение до 600x600 (LANCZOS).
# Использование: python3 crop.py <WORK> <crops.json>
# crops.json: {"<имя файла без .jpg в photos/dl>": [cx, cy, side]}
#   cx, cy — центр кропа в долях ширины/высоты (0..1), side — сторона в пикселях
#   исходника (1200 px по ширине); кроп прижимается к краям, если вылезает.
# Результат: <WORK>/photos/sq/<имя>.jpg
import sys, json
from PIL import Image

W = sys.argv[1]
for name, (cx, cy, side) in json.load(open(sys.argv[2])).items():
    im = Image.open(f"{W}/photos/dl/{name}.jpg").convert("RGB")
    w, h = im.size
    side = min(side, w, h)
    x = max(0, min(w - side, int(cx * w - side / 2)))
    y = max(0, min(h - side, int(cy * h - side / 2)))
    im.crop((x, y, x + side, y + side)).resize((600, 600), Image.LANCZOS).save(
        f"{W}/photos/sq/{name}.jpg", quality=93)
    print(name, (w, h), "->", (x, y, side))
