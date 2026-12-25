# Рендер видео «What is this called?» (1080x1920, 30 fps).
# Использование: python3 render.py <WORK> <config.json> [full|preview]
#   WORK — рабочая папка (fonts/, audio/, photos/sq/ — см. README.md)
#   preview — только контакт-лист кадров и 2 крупных кадра рядом с out
import sys, os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import soundfile as sf
from scipy.signal import resample_poly

S = sys.argv[1]
CFG = json.load(open(sys.argv[2]))
MODE = sys.argv[3] if len(sys.argv) > 3 else 'full'   # full | preview
W, H, FPS = 1080, 1920, 30
CARD = float(CFG.get('card', 6.0))          # длительность карточки, с
CW, CH = CFG.get('clip', [600, 600])       # размер видео/фото в кадре
FONTS = f"{S}/fonts"

def figtree(sz, wght=800):
    f = ImageFont.truetype(f"{FONTS}/Figtree.ttf", sz)
    try: f.set_variation_by_axes([wght])
    except Exception: pass
    return f
def noto(sz, wght=500):
    f = ImageFont.truetype(f"{FONTS}/NotoSans.ttf", sz)
    try: f.set_variation_by_axes([100, wght])
    except Exception: pass
    return f
LILITA = f"{FONTS}/LilitaOne.ttf"

# ---------- static pieces ----------
def make_flag(w=246):
    sc = 4; fw, fh = w * sc, int(w / 1.9) * sc
    im = Image.new('RGB', (fw, fh), 'white'); d = ImageDraw.Draw(im)
    sh = fh / 13
    for i in range(13):
        if i % 2 == 0: d.rectangle([0, round(i * sh), fw, round((i + 1) * sh)], fill='#B22234')
    cw, ch = fw * 0.4, sh * 7
    d.rectangle([0, 0, cw, ch], fill='#3C3B6E')
    def star(cx, cy, r):
        pts = []
        for k in range(10):
            ang = -math.pi / 2 + k * math.pi / 5
            rr = r if k % 2 == 0 else r * 0.382
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        d.polygon(pts, fill='white')
    gx, gy = cw / 12, ch / 10
    r = gy * 0.8
    for row in range(9):
        n = 6 if row % 2 == 0 else 5
        for c in range(n):
            col = 2 * c + (1 if row % 2 == 0 else 2)
            star(col * gx, (row + 1) * gy, r)
    im = im.resize((fw // sc, fh // sc), Image.LANCZOS).convert('RGBA')
    m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=16, fill=255)
    im.putalpha(m)
    return im

def shadow_of(img, blur, alpha=110, grow=0):
    a = img.split()[-1]
    pad = blur * 3
    base = Image.new('L', (img.width + 2 * pad, img.height + 2 * pad), 0)
    base.paste(a, (pad, pad))
    base = base.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * alpha // 255)
    sh = Image.new('RGBA', base.size, (20, 40, 80, 0)); sh.putalpha(base)
    return sh, pad

def make_bg(topic):
    top, bot = np.array([214, 236, 255]), np.array([184, 220, 250])
    g = np.linspace(0, 1, H)[:, None]
    arr = (top * (1 - g) + bot * g).astype(np.uint8)
    bg = Image.fromarray(np.repeat(arr[:, None, :], W, axis=1).reshape(H, W, 3)).convert('RGBA')
    # soft decorative circles
    deco = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dd = ImageDraw.Draw(deco)
    for (x, y, r) in [(80, 520, 160), (1010, 1150, 200), (120, 1600, 120), (960, 420, 90)]:
        dd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 60))
    bg = Image.alpha_composite(bg, deco.filter(ImageFilter.GaussianBlur(6)))
    flag = make_flag()
    sh, pad = shadow_of(flag, 8, 90)
    fx, fy = (W - flag.width) // 2, 92
    bg.alpha_composite(sh, (fx - pad, fy - pad + 6)); bg.alpha_composite(flag, (fx, fy))
    d = ImageDraw.Draw(bg)
    f = figtree(86, 800)
    d.text((W // 2, fy + flag.height + 78), CFG.get("question", "What is this called?"), font=f, fill='#16294A', anchor='mm')
    # topic plaque
    ft = figtree(44, 700)
    tw = d.textlength(topic, font=ft)
    pw, ph = int(tw + 70), 78
    pl = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
    ImageDraw.Draw(pl).rounded_rectangle([0, 0, pw - 1, ph - 1], radius=39, fill=(255, 255, 255, 235))
    ImageDraw.Draw(pl).text((pw // 2, ph // 2 + 1), topic, font=ft, fill='#16294A', anchor='mm')
    sh, pad = shadow_of(pl, 8, 60)
    px, py = (W - pw) // 2, 1790 - ph // 2
    bg.alpha_composite(sh, (px - pad, py - pad + 4)); bg.alpha_composite(pl, (px, py))
    return bg

PHOTO_CY = CFG.get('photo_cy', 790)
def make_photo(path):
    ph = (path if isinstance(path, Image.Image) else Image.open(path)).convert('RGB').resize((CW, CH), Image.LANCZOS)
    B, R = 10, 40
    fw, fh = CW + 2 * B, CH + 2 * B
    fr = Image.new('RGBA', (fw, fh), (0, 0, 0, 0))
    m = Image.new('L', (fw, fh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, fw - 1, fh - 1], radius=R, fill=255)
    white = Image.new('RGBA', (fw, fh), (255, 255, 255, 255)); fr.paste(white, (0, 0), m)
    pm = Image.new('L', (CW, CH), 0); ImageDraw.Draw(pm).rounded_rectangle([0, 0, CW - 1, CH - 1], radius=R - B, fill=255)
    fr.paste(ph, (B, B), pm)
    sh, pad = shadow_of(fr, 22, 120)
    comp = Image.new('RGBA', (sh.width, sh.height + 18), (0, 0, 0, 0))
    comp.alpha_composite(sh, (0, 18)); comp.alpha_composite(fr, (pad, pad))
    return comp

# Видео-карточки: поле "video" (имя в <WORK>/clips без .mp4) — клип размера "clip" (по умолчанию 600x600), 30 fps,
# подготовленный заранее (ffmpeg crop+scale). Клип играет с начала карточки и зацикливается.
PH_PAD = 22 * 3 + 10
PH_MASK = Image.new('L', (CW, CH), 0); ImageDraw.Draw(PH_MASK).rounded_rectangle([0, 0, CW - 1, CH - 1], radius=30, fill=255)
def read_clip(name):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', f"{S}/clips/{name}.mp4", '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                          '-s', f'{CW}x{CH}', '-r', str(FPS), '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, CH, CW, 3)
_clip = {}
def photo_at(ci, t):
    c = cards[ci]
    if 'video' not in c: return PH[ci]
    if ci not in _clip: _clip.clear(); _clip[ci] = read_clip(c['video'])
    fr = _clip[ci]; img = PH[ci].copy()
    img.paste(Image.fromarray(fr[int(t * FPS) % len(fr)]), (PH_PAD, PH_PAD), PH_MASK)
    return img

WORD_CY = CFG.get('word_cy', 1335)
MAXW = 880
def word_layer(text):
    lines = [text]
    two = (' ' in text and len(text) > 10)
    if two:
        a, b = text.split(' ', 1); lines = [a, b]
    size = 128 if two else 170
    while True:
        f = ImageFont.truetype(LILITA, size)
        dummy = ImageDraw.Draw(Image.new('L', (1, 1)))
        wmax = max(dummy.textlength(l, font=f) for l in lines)
        if wmax + size * 0.3 <= MAXW or size <= 60: break
        size -= 4
    depth = max(6, int(size * 0.075)); sw_d = max(4, int(size * 0.05)); sw_w = sw_d + max(6, int(size * 0.07))
    lh = int(size * 1.02)
    cw, chh = int(wmax + 2 * sw_w + 40), int(lh * len(lines) + depth + 2 * sw_w + 40)
    im = Image.new('RGBA', (cw, chh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    def draw_all(dx, dy, **kw):
        for i, l in enumerate(lines):
            d.text((cw // 2 + dx, sw_w + 20 + lh * i + lh // 2 + dy), l, font=f, anchor='mm', **kw)
    for o in range(0, depth + 1):
        draw_all(0, o, fill='white', stroke_width=sw_w, stroke_fill='white')
    for o in range(depth, 0, -1):
        draw_all(0, o, fill='#C81E1E', stroke_width=sw_d, stroke_fill='#6E0B0B')
    draw_all(0, 0, fill='#FFD31A', stroke_width=sw_d, stroke_fill='#6E0B0B')
    sh, pad = shadow_of(im, 10, 70)
    comp = Image.new('RGBA', sh.size, (0, 0, 0, 0)); comp.alpha_composite(sh, (0, 8)); comp.alpha_composite(im, (pad, pad))
    bb = im.getbbox()
    return comp, (bb[3] - bb[1]), size

def ipa_layer(ipa):
    f = noto(58, 600)
    if CFG.get('ipa_bold'): f.set_variation_by_axes([600, 100])   # оси шрифта: wght, wdth
    d = ImageDraw.Draw(Image.new('L', (1, 1)))
    bb = d.textbbox((0, 0), ipa, font=f)
    tw = bb[2] - bb[0]
    pw, ph = tw + 64, 96
    im = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); dd = ImageDraw.Draw(im)
    dd.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=30, fill=(255, 255, 255, 190))
    dd.text((pw // 2, ph // 2), ipa, font=f, fill='#16294A', anchor='mm')
    return im

# Фраза с пропуском (видео с глаголами): поле "sentence" у карточки, пропуск — "___", ответ — "answer"
# (по умолчанию word строчными). До ответа — подчёркнутый пропуск, после — слово в нём красным.
SENT_CY = CFG.get('sent_cy', 1185)
def sentence_layers(text, answer):
    pre, post = text.split('___')
    size = 70
    while True:
        f = figtree(size, 700); d = ImageDraw.Draw(Image.new('L', (1, 1)))
        a, c, g = d.textlength(pre, font=f), d.textlength(post, font=f), max(d.textlength(answer, font=f) + 16, 200)
        if a + g + c <= 880 or size <= 36: break
        size -= 2
    pw, ph = int(a + g + c + 80), 122
    res = []
    for filled in (False, True):
        im = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=36, fill=(255, 255, 255, 240))
        y = ph // 2 + int(size * .33)
        d.text((40, y), pre, font=f, fill='#16294A', anchor='ls')
        d.text((40 + a + g, y), post, font=f, fill='#16294A', anchor='ls')
        if filled: d.text((40 + a + g / 2, y), answer, font=f, fill='#C81E1E', anchor='ms')
        else: d.rounded_rectangle([40 + a + 2, y + 6, 40 + a + g - 2, y + 11], radius=2, fill='#C81E1E')
        sh, pad = shadow_of(im, 10, 70)
        comp = Image.new('RGBA', sh.size, (0, 0, 0, 0)); comp.alpha_composite(sh, (0, 5)); comp.alpha_composite(im, (pad, pad))
        res.append(comp)
    return res

TIM_R = 118
def timer_img(digit, p, scale=1.0):
    s = 2; R = TIM_R * s; size = R * 2 + 24 * s
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = size // 2
    d.ellipse([c - R, c - R, c + R, c + R], fill=(34, 34, 38, 255), outline=(255, 255, 255, 255), width=6 * s)
    # filling sector
    if p > 0:
        d.pieslice([c - R + 8 * s, c - R + 8 * s, c + R - 8 * s, c + R - 8 * s], -90, -90 + 360 * p, fill=(92, 96, 108, 255))
    r2 = int(R * 0.78)
    d.ellipse([c - r2, c - r2, c + r2, c + r2], outline=(210, 210, 215, 255), width=3 * s)
    r3 = int(R * 0.62)
    d.ellipse([c - r3, c - r3, c + r3, c + r3], outline=(210, 210, 215, 255), width=3 * s)
    d.line([c - R + 8 * s, c, c + R - 8 * s, c], fill=(210, 210, 215, 255), width=3 * s)
    d.line([c, c - R + 8 * s, c, c + R - 8 * s], fill=(210, 210, 215, 255), width=3 * s)
    f = figtree(150 * s, 800)
    d.text((c, c + 4 * s), str(digit), font=f, fill='white', anchor='mm', stroke_width=3 * s, stroke_fill=(34, 34, 38))
    out = im.resize((int(size / s * scale), int(size / s * scale)), Image.LANCZOS)
    return out

def spring(t, k=8.5, w=14.0):
    if t <= 0: return 0.0
    return 1 - math.exp(-k * t) * math.cos(w * t)

def paste_center(base, layer, cx, cy, scale=1.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01: return
    if abs(scale - 1) > 1e-3:
        layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.BILINEAR)
    if alpha < 0.999:
        a = layer.split()[-1].point(lambda v: int(v * alpha)); layer = layer.copy(); layer.putalpha(a)
    base.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))

# ---------- build ----------
topic = CFG['topic']; cards = [dict(c) for c in CFG['cards']]; SL = [sentence_layers(c['sentence'], c.get('answer', c['word'].lower())) if c.get('sentence') else None for c in cards]; out = CFG['out'].replace('<WORK>', S)
# Последняя карточка: вместо названия — призыв (надпись и голос, ключ 'cta' в words.json), без МФА.
# Отключить: "last_cta": "" в конфиге.
CTA = CFG.get('last_cta', 'Write in the comments')
if CTA:
    cards[-1].update(word=CTA, ipa='', audio='cta')
os.makedirs(os.path.dirname(out), exist_ok=True)
BG = make_bg(topic)
PH = [make_photo(f"{S}/photos/sq/{c['photo']}.jpg") if 'video' not in c else make_photo(Image.new('RGB', (CW, CH))) for c in cards]
WL = [word_layer(c['word']) for c in cards]
IL = [ipa_layer(c['ipa']) if c['ipa'] else None for c in cards]
for c, (wl, hgt, sz) in zip(cards, WL):
    print(c['word'], 'font', sz, 'layer', wl.size, 'text h', hgt)

T_PHOTO, T_TIMER, T_WORD, T_IPA = 0.12, 1.45, 4.55, 4.8

def frame(ci, t):
    im = BG.copy()
    # photo
    tp = t - T_PHOTO
    if ci == 0:
        # первое фото видно с первого кадра — оно и становится обложкой рилса
        paste_center(im, photo_at(0, t), W / 2, PHOTO_CY + 9, 1 + 0.012 * math.sin(2 * math.pi * max(0, t - 0.8) / 2.6))
    elif tp > 0:
        sc = spring(tp, 7.5, 13.0)
        if CW > 700: sc = 1 - 0.12 * math.exp(-14 * tp)   # широкое видео: мягкое появление, не задевает заголовок
        sc *= 1 + 0.012 * math.sin(2 * math.pi * max(0, t - 0.8) / 2.6)
        paste_center(im, photo_at(ci, t), W / 2, PHOTO_CY + 9, sc, min(1, tp / 0.1))
    # фраза с пропуском; на последней карточке пропуск не раскрывается
    if SL[ci]:
        done = t >= T_WORD and not (CTA and ci == len(cards) - 1)
        paste_center(im, SL[ci][done], W / 2, SENT_CY, 1.0, 1.0 if ci == 0 else min(1, t / 0.25))
    # timer
    if T_TIMER <= t < T_WORD + 0.12:
        lt = t - 1.5
        if lt < 0: digit, p = 3, 0.0
        else:
            n = min(2, int(lt)); digit = 3 - n; p = min(1.0, lt - n)
        a = 1.0; sc = min(1.0, spring(t - T_TIMER, 9, 16)) if t - T_TIMER < 0.25 else 1.0
        if t >= T_WORD: a = max(0, 1 - (t - T_WORD) / 0.12); sc = 1 - 0.3 * (t - T_WORD) / 0.12
        paste_center(im, timer_img(digit, p), W / 2, WORD_CY, sc, a)
    # word
    tw = t - T_WORD
    if tw > 0:
        wl, hgt, _ = WL[ci]
        paste_center(im, wl, W / 2, WORD_CY, spring(tw, 9.0, 14.0), min(1, tw / 0.08))
        ti = t - T_IPA
        if ti > 0 and IL[ci] is not None:
            il = IL[ci]
            y = WORD_CY + hgt / 2 + 40 + il.height / 2 + 12 * max(0, 1 - ti / 0.25)
            paste_center(im, il, W / 2, y, 1.0, min(1, ti / 0.25))
    im = im.convert('RGB')
    # blur transitions
    BL = 0.2
    r = 0
    if ci > 0 and t < BL: r = 14 * (1 - t / BL)
    if ci < len(cards) - 1 and t > CARD - BL: r = 14 * (t - (CARD - BL)) / BL
    if r > 0.5: im = im.filter(ImageFilter.GaussianBlur(r))
    return im

if MODE == 'preview':
    shots = []
    for ci in range(len(cards)):
        for t in (0.3, 2.0, 4.7, 5.5):
            shots.append(frame(ci, t).resize((270, 480)))
    cols = 8; rows = math.ceil(len(shots) / cols)
    sheet = Image.new('RGB', (cols * 270, rows * 480), 'white')
    for i, s in enumerate(shots): sheet.paste(s, ((i % cols) * 270, (i // cols) * 480))
    sheet.save(out.replace('.mp4', '_frames.jpg'), quality=85)
    for t in (2.0, 5.6):
        frame(int(CFG.get('detail', 0)), t).save(out.replace('.mp4', f'_detail_{t}.png'))
    sys.exit()

# ---------- audio ----------
SR = 48000
total = CARD * len(cards)
mix = np.zeros(int(total * SR) + SR)
def load(k):
    a, sr = sf.read(f"{S}/audio/{k}.wav")
    return resample_poly(a, SR // 8000, sr // 8000) if sr != SR else a
def add(a, t, g=1.0):
    i = int(t * SR); mix[i:i + len(a)] += a * g
q = load(CFG.get('q_audio', 'q'))
def beep(f):
    n = int(0.14 * SR); tt = np.arange(n) / SR
    env = np.minimum(1, tt / 0.005) * np.exp(-tt * 18)
    return 0.32 * np.sin(2 * np.pi * f * tt) * env
for ci, c in enumerate(cards):
    t0 = ci * CARD
    add(q, t0 + 0.2, 0.95)
    for k, f in enumerate((440, 440, 880)): add(beep(f), t0 + 1.5 + k)
    add(load(c['audio']), t0 + T_WORD + 0.1)
mix = mix[:int(total * SR)]
pk = np.abs(mix).max()
if pk > 0.95: mix *= 0.95 / pk
wav = out.replace('.mp4', '.wav'); sf.write(wav, mix.astype(np.float32), SR)

# ---------- video ----------
cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
       '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-maxrate', '12M', '-bufsize', '24M',
       '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-level', '4.1',
       '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
       '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-shortest', out]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
nf = int(CARD * FPS)
for ci in range(len(cards)):
    for fi in range(nf):
        p.stdin.write(frame(ci, fi / FPS).tobytes())
    print('card', ci + 1, 'done', flush=True)
p.stdin.close(); p.wait()
print('OK', out)
