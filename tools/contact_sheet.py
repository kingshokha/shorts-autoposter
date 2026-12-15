# Контакт-лист картинок с подписями (для проверки фото глазами).
# Использование: python3 contact_sheet.py <WORK> <out.jpg> img1.jpg img2.jpg ...
# Подпись = имя файла без расширения. 5 колонок по 330 px.
import sys, os
from PIL import Image, ImageDraw, ImageFont

W, out, files = sys.argv[1], sys.argv[2], sys.argv[3:]
T, cols = 330, 5
rows = (len(files) + cols - 1) // cols
img = Image.new("RGB", (cols * T, rows * (T + 30)), "white")
d = ImageDraw.Draw(img)
f = ImageFont.truetype(f"{W}/fonts/NotoSans.ttf", 18)
for i, p in enumerate(files):
    im = Image.open(p).convert("RGB")
    im.thumbnail((T - 6, T - 6))
    x, y = (i % cols) * T, (i // cols) * (T + 30)
    img.paste(im, (x + 3 + (T - 6 - im.width) // 2, y + 3 + (T - 6 - im.height) // 2))
    d.text((x + 5, y + T + 3), os.path.splitext(os.path.basename(p))[0], fill="black", font=f)
img.save(out, quality=85)
print(out)
