"""Свежие просмотры сегодняшних роликов для виджета на телефоне (workflow live.yml).

Дежурит 5,5 часа и сам запускает себе смену. Каждые 30 минут, а также по кнопке
«Обновить» в виджете собирает ролики за сегодня и вчера из всех каналов и кладёт
live.json в отдельную ветку live-data (чтобы не пересобирать сайт и не засорять main).
Раз в час запускает полный сбор analytics.yml.

Кнопка не хранит ключей: виджет шлёт пустой сигнал в тему ntfy.sh, здесь её слушают.
Сигнал может послать любой, кто знает тему, но он только ускоряет сбор (не чаще раза в MIN_GAP).
"""
import base64
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import requests

import analytics as A
import publish as P

TOPIC = "vw-747f410bb336181018e8"
BRANCH = "live-data"
STEP = 1800          # автоматический сбор, секунд
SHIFT = 5.4 * 3600   # длина дежурства
MIN_GAP = 40         # не собирать по кнопке чаще
LAST = 15            # сколько последних публикаций смотреть в канале
REPO = os.environ.get("GITHUB_REPOSITORY", "")
GH = "https://api.github.com"
HEAD = {"Authorization": f"Bearer {os.environ.get('GH_TOKEN', '')}", "Accept": "application/vnd.github+json"}


def item(pid, when, title, url, views, likes):
    return {"id": str(pid), "t": int(when * 1000), "title": A.first_line(title), "url": url,
            "views": views, "likes": likes}


def each(fn, posts):
    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(fn, posts))


def instagram(since):
    token = P.load_token()["token"]
    posts = A.paged(P.API, "me/media", token, limit=LAST, fields="id,caption,permalink,timestamp,like_count,media_product_type")
    posts = [m for m in posts if A.ts(m["timestamp"]) >= since and m.get("media_product_type") == "REELS"]
    return each(lambda m: item(m["id"], A.ts(m["timestamp"]), m.get("caption"), m.get("permalink"),
                               A.insights(P.API, f"{m['id']}/insights", token, ["views"]).get("views"),
                               m.get("like_count")), posts)


def facebook(since):
    page_id, _, token, _ = P.fb_target()
    posts = A.paged(P.FB_API, f"{page_id}/video_reels", token, limit=LAST, fields="id,description,created_time,permalink_url")

    def one(v):
        ins = A.metrics(A.get(P.FB_API, f"{v['id']}/video_insights", token).get("data", []))
        url = v.get("permalink_url") or ""
        return item(v["id"], A.ts(v["created_time"]), v.get("description"),
                    "https://www.facebook.com" + url if url.startswith("/") else url,
                    ins.get("blue_reels_play_count") or ins.get("fb_reels_total_plays"),
                    ins.get("post_video_likes_by_reaction_type"))
    return each(one, [v for v in posts if A.ts(v["created_time"]) >= since])


def threads(since):
    token = P.load_token(P.TH_TOKEN_FILE, "THREADS_TOKEN")["token"]
    posts = A.paged(P.TH_API, "me/threads", token, limit=40, fields="id,text,timestamp,permalink")

    def one(t):
        ins = A.insights(P.TH_API, f"{t['id']}/insights", token, ["views", "likes"])
        return item(t["id"], A.ts(t["timestamp"]), t.get("text"), t.get("permalink"), ins.get("views"), ins.get("likes"))
    return each(one, [t for t in posts if A.ts(t["timestamp"]) >= since])


def youtube(since):
    head = {"Authorization": f"Bearer {P.yt_access_token()}"}

    def yt(path, **params):
        r = requests.get(f"https://www.googleapis.com/youtube/v3/{path}", params=params, headers=head, timeout=30)
        if r.status_code >= 400:
            raise RuntimeError(f"{path}: {r.status_code} {r.text[:200]}")
        return r.json()["items"]
    uploads = yt("channels", part="contentDetails", mine="true")[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in yt("playlistItems", part="contentDetails", playlistId=uploads, maxResults=LAST)]
    out = []
    for v in yt("videos", part="snippet,statistics", id=",".join(ids)) if ids else []:
        s = v["statistics"]
        out.append(item(v["id"], A.ts(v["snippet"]["publishedAt"]), v["snippet"]["title"].replace("#shorts", ""),
                        f"https://www.youtube.com/shorts/{v['id']}", int(s.get("viewCount", 0)), int(s.get("likeCount", 0))))
    return [v for v in out if v["t"] >= since * 1000]


def tiktok(since):
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "--dump-json", "--playlist-items", f"1:{LAST}",
                        f"https://www.tiktok.com/@{A.TT_USER}"], capture_output=True, text=True, timeout=60)
    rows = [json.loads(line) for line in r.stdout.splitlines()]
    if not rows:
        raise RuntimeError(f"TikTok не ответил: {r.stderr.strip()[-200:]}")
    out = []
    for v in rows:
        when = v.get("timestamp") or int(v["id"]) >> 32  # в номере ролика TikTok записано время публикации
        out.append(item(v["id"], when, v.get("description") or v.get("title"),
                        f"https://www.tiktok.com/@{A.TT_USER}/video/{v['id']}", v.get("view_count"), v.get("like_count")))
    return [v for v in out if v["t"] >= since * 1000]


CHANNELS = {"instagram": instagram, "youtube": youtube, "facebook": facebook, "tiktok": tiktok, "threads": threads}


def collect(prev):
    """Все каналы сразу. Канал с ошибкой остаётся с прошлыми цифрами и прошлым временем."""
    now = datetime.now(A.TZ)
    since = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    old = {c["id"]: c for c in prev.get("channels", [])}

    def one(pair):
        cid, fn = pair
        start = time.time()
        try:
            items = sorted(fn(since), key=lambda v: -v["t"])
            print(f"  {cid}: {len(items)} за {time.time() - start:.1f} с", flush=True)
            return {"id": cid, "at": int(time.time() * 1000), "items": items}
        except Exception as e:  # noqa: BLE001 — один канал не мешает другим
            print(f"  {cid}: ошибка: {str(e)[:250]}", flush=True)
            return old.get(cid) or {"id": cid, "at": None, "items": []}
    return {"updated": int(time.time() * 1000), "channels": each(one, CHANNELS.items())}


def load():
    r = requests.get(f"{GH}/repos/{REPO}/contents/live.json", params={"ref": BRANCH}, headers=HEAD, timeout=30)
    if r.status_code != 200:
        return {}, None
    d = r.json()
    return json.loads(base64.b64decode(d["content"])), d["sha"]


def save(data, sha):
    when = datetime.now(A.TZ).strftime("%Y-%m-%d %H:%M")
    body = {"message": f"Просмотры {when}", "branch": BRANCH,
            "content": base64.b64encode(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()).decode()}
    r = requests.put(f"{GH}/repos/{REPO}/contents/live.json", headers=HEAD, json={**body, **({"sha": sha} if sha else {})}, timeout=30)
    r.raise_for_status()


def refresh():
    start = time.time()
    data, sha = load()
    save(collect(data), sha)
    print(f"{datetime.now(A.TZ):%H:%M:%S} готово за {time.time() - start:.1f} с", flush=True)


def dispatch(workflow):
    r = requests.post(f"{GH}/repos/{REPO}/actions/workflows/{workflow}/dispatches", headers=HEAD,
                      json={"ref": os.environ.get("GITHUB_REF_NAME", "main")}, timeout=30)
    print(f"запуск {workflow}: {r.status_code}", flush=True)


def listen(signal):
    """Ждать сигналы кнопки. При обрыве связи подключиться снова и не потерять пропущенный."""
    since = int(time.time())
    while True:
        try:
            with requests.get(f"https://ntfy.sh/{TOPIC}/json", params={"since": since}, stream=True, timeout=(15, 120)) as r:
                r.raise_for_status()
                for line in r.iter_lines():
                    d = json.loads(line) if line else {}
                    if d.get("event") == "message":
                        since = d["id"]
                        print(f"сигнал кнопки {datetime.now(A.TZ):%H:%M:%S}", flush=True)
                        signal.set()
        except (requests.RequestException, ValueError) as e:
            print(f"ntfy: {type(e).__name__}", flush=True)
            time.sleep(10)


def main():
    shift = float(os.environ.get("SHIFT_SECONDS") or SHIFT)
    signal = threading.Event()
    threading.Thread(target=listen, args=(signal,), daemon=True).start()
    if os.environ.get("SHIFT_SECONDS"):  # пробный запуск сам «нажимает кнопку» через минуту
        threading.Timer(60, lambda: requests.post(f"https://ntfy.sh/{TOPIC}", data="refresh", timeout=15)).start()
    end, last, full = time.time() + shift, 0, time.time()
    while time.time() < end:
        pressed = signal.wait(timeout=max(0, min(last + STEP, end) - time.time()))
        signal.clear()
        if time.time() >= end and not pressed:
            break
        if pressed and time.time() - last < MIN_GAP:
            continue
        try:
            refresh()
        except (requests.RequestException, ValueError, KeyError) as e:
            print(f"сбой: {str(e)[:200]}", flush=True)
        last = time.time()
        if last - full >= 3600 - 60:
            dispatch("analytics.yml")
            full = last
    if not os.environ.get("SHIFT_SECONDS"):
        dispatch("live.yml")


if __name__ == "__main__":
    main()
