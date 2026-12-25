# Клипы Pexels: поиск рабочей ссылки, скачивание, контакт-лист, нарезка.
#   python3 get_clip.py <WORK> dl <имя>=<id> [...]        -> clips/src/<имя>_<id>.mp4 и лист кадров work/clips_*.jpg
#   python3 get_clip.py <WORK> cut <clips.json>           -> clips/<имя>.mp4 (размер из "size", 30 fps, без звука)
# clips.json: {"size": [920, 690], "dur": 7.2, "clips": {"grating": {"src": "grating_3196601", "ss": 2, "cx": 0.5, "cy": 0.5, "zoom": 1}}}
#   ss — старт в секундах; cx, cy — центр кадра (доли); zoom > 1 — крупнее; speed — ускорение (по умолчанию 1).
#   Если от ss до конца меньше dur, клип проигрывается туда-обратно (без рывка на стыке).
import sys, os, json, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw

W, MODE = sys.argv[1], sys.argv[2]
SRC = f"{W}/clips/src"; os.makedirs(SRC, exist_ok=True); os.makedirs(f"{W}/work", exist_ok=True)
SIZES = ["hd_1920_1080", "hd_1080_1920", "hd_2048_1080", "hd_1080_2048", "hd_1280_720", "hd_720_1280", "hd_1366_720",
         "hd_720_1366", "uhd_2560_1440", "uhd_1440_2560", "uhd_2732_1440", "uhd_1440_2732", "uhd_3840_2160", "uhd_2160_3840",
         "uhd_4096_2160", "uhd_2160_4096", "sd_960_540", "sd_540_960"]
FPS = [25, 30, 24, 50, 60]

def head(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, method="HEAD", headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as r:
            return r.status == 200
    except Exception:
        return False

def probe(p):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height,duration:format=duration", "-of", "json", p], capture_output=True, text=True, check=True).stdout)
    s = j["streams"][0]
    return s["width"], s["height"], float(s.get("duration") or j["format"]["duration"])

def dl(a):
    name, vid = a.split("="); p = f"{SRC}/{name}_{vid}.mp4"
    if not os.path.exists(p):
        urls = [f"https://videos.pexels.com/video-files/{vid}/{vid}-{s}_{f}fps.mp4" for s in SIZES for f in FPS]
        with ThreadPoolExecutor(12) as ex: ok = list(ex.map(head, urls))
        good = [u for u, o in zip(urls, ok) if o]
        if not good: return print(a, "НЕТ ССЫЛКИ") or None
        for u in good:   # имя файла иногда обещает больше, чем в нём есть: берём первый с длинной стороной >= 1900
            subprocess.run(["curl", "-sf", "-o", p, u], check=True)
            if max(probe(p)[:2]) >= 1900: break
    return p

if MODE == "dl":
    ps = [p for p in map(dl, sys.argv[3:]) if p]
    n, tw, th = 6, 230, 230
    sheet = Image.new("RGB", (tw * n, (th + 22) * len(ps)), "white"); d = ImageDraw.Draw(sheet)
    for r, p in enumerate(ps):
        w, h, dur = probe(p); d.text((6, r * (th + 22) + 4), f"{os.path.basename(p)}  {w}x{h}  {dur:.1f}s", fill="black")
        for i in range(n):
            t = dur * (i + 0.3) / n; q = f"{W}/work/_t.jpg"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", p, "-frames:v", "1", "-vf",
                            f"scale={tw}:{th}:force_original_aspect_ratio=decrease", q], check=True)
            im = Image.open(q); sheet.paste(im, (i * tw, r * (th + 22) + 20)); d.text((i * tw + 4, r * (th + 22) + 24), f"{t:.1f}", fill="red")
    out = f"{W}/work/clips_{len(os.listdir(W + '/work'))}.jpg"; sheet.save(out, quality=82); print("лист:", out)
else:
    cfg = json.load(open(sys.argv[3])); tw, th = cfg.get("size", [920, 690]); D = cfg.get("dur", 7.2)
    for name, c in cfg["clips"].items():
        p = f"{SRC}/{c['src']}.mp4"; w, h, dur = probe(p); z = c.get("zoom", 1); sp = c.get("speed", 1); ss = c.get("ss", 0)
        cw = min(w, h * tw / th) / z; ch = cw * th / tw
        x = min(max(c.get("cx", .5) * w - cw / 2, 0), w - cw); y = min(max(c.get("cy", .5) * h - ch / 2, 0), h - ch)
        vf = f"crop={int(cw)}:{int(ch)}:{int(x)}:{int(y)},scale={tw}:{th}:flags=lanczos,setsar=1,setpts=(PTS-STARTPTS)/{sp},fps=30"
        if (dur - ss) / sp < D: vf += ",split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", str(min(dur - ss, D * sp)), "-i", p, "-an", "-filter_complex", vf, "-t", str(D),
                        "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", "-pix_fmt", "yuv420p", f"{W}/clips/{name}.mp4"], check=True)
        print(name, "%.1f с" % probe(f"{W}/clips/{name}.mp4")[2])
