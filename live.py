"""Свежие просмотры сегодняшних роликов для виджета на телефоне (workflow live.yml).

Дежурит 5,4 часа и сам запускает себе смену. Каждые 5 минут собирает ролики за сегодня
и вчера из всех каналов (это 2-3 секунды) и кладёт live.json в отдельную ветку live-data:
там всегда один коммит, сайт не пересобирается, main не засоряется. Кнопка «Обновить» в
виджете просто берёт этот файл. Раз в час запускает полный сбор analytics.yml.
"""
import base64
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import requests

import analytics as A
import publish as P

BRANCH = "live-data"
STEP = 300           # сбор, секунд
TIKTOK_STEP = 840    # TikTok читаем со страницы профиля, поэтому реже
SHIFT = 5.4 * 3600   # длина дежурства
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


CHANNELS = {"instagram": instagram, "youtube": youtube, "facebook": facebook, "tiktok": tiktok}


def collect(prev):
    """Все каналы сразу. Канал с ошибкой остаётся с прошлыми цифрами и прошлым временем."""
    now = datetime.now(A.TZ)
    since = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    old = {c["id"]: c for c in prev.get("channels", [])}

    def one(pair):
        cid, fn = pair
        start = time.time()
        if cid == "tiktok" and start * 1000 - (old.get(cid, {}).get("at") or 0) < TIKTOK_STEP * 1000:
            return old[cid]
        try:
            items = sorted(fn(since), key=lambda v: -v["t"])
            # p: просмотры на прошлом сборе, по ним виджет считает изменение, пока сам не с чем сравнить
            was = {v["id"]: v["views"] for v in old.get(cid, {}).get("items", [])}
            for v in items:
                v["p"] = was.get(v["id"])
            print(f"  {cid}: {len(items)} за {time.time() - start:.1f} с", flush=True)
            return {"id": cid, "at": int(time.time() * 1000), "items": items}
        except Exception as e:  # noqa: BLE001 — один канал не мешает другим
            print(f"  {cid}: ошибка: {str(e)[:250]}", flush=True)
            return old.get(cid) or {"id": cid, "at": None, "items": []}
    channels = each(one, CHANNELS.items())
    # TikTok склеивает подпись в одну строку: берём название того же ролика из другого канала
    names = {v["title"] for c in channels if c["id"] != "tiktok" for v in c["items"]}
    for v in next(c for c in channels if c["id"] == "tiktok")["items"]:
        v["title"] = next((n for n in names if n and v["title"].startswith(n)), v["title"])
    return {"updated": int(time.time() * 1000), "channels": channels}


def gh(method, path, **kw):
    r = requests.request(method, f"{GH}/repos/{REPO}/{path}", headers=HEAD, timeout=30, **kw)
    r.raise_for_status()
    return r.json()


def load():
    try:
        return json.loads(base64.b64decode(gh("GET", f"contents/live.json?ref={BRANCH}")["content"]))
    except (requests.RequestException, ValueError, KeyError) as e:
        print(f"прошлых данных нет: {str(e)[:150]}", flush=True)
        return {}


def save(data):
    """Один коммит без предков вместо прошлого: история ветки не растёт."""
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    tree = gh("POST", "git/trees", json={"tree": [{"path": "live.json", "mode": "100644", "type": "blob", "content": text}]})
    when = datetime.now(A.TZ).strftime("%Y-%m-%d %H:%M")
    commit = gh("POST", "git/commits", json={"message": f"Просмотры {when}", "tree": tree["sha"], "parents": []})
    gh("PATCH", f"git/refs/heads/{BRANCH}", json={"sha": commit["sha"], "force": True})


def dispatch(workflow):
    r = requests.post(f"{GH}/repos/{REPO}/actions/workflows/{workflow}/dispatches", headers=HEAD,
                      json={"ref": os.environ.get("GITHUB_REF_NAME", "main")}, timeout=30)
    print(f"запуск {workflow}: {r.status_code}", flush=True)


def main():
    shift = float(os.environ.get("SHIFT_SECONDS") or SHIFT)
    end, full, data = time.time() + shift, time.time(), load()
    while time.time() < end:
        start = time.time()
        try:
            data = collect(data)
            save(data)
            print(f"{datetime.now(A.TZ):%H:%M:%S} готово за {time.time() - start:.1f} с", flush=True)
        except (requests.RequestException, ValueError, KeyError) as e:
            print(f"сбой: {str(e)[:200]}", flush=True)
        if start - full >= 3600 - 60:
            dispatch("analytics.yml")
            full = start
        time.sleep(max(0, min(start + STEP, end) - time.time()))
    if not os.environ.get("SHIFT_SECONDS"):
        dispatch("live.yml")


if __name__ == "__main__":
    main()
