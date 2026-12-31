"""Собирает статистику Instagram, Facebook и Threads для дашборда (dashboard.html),
а также общие просмотры всех каналов, включая YouTube и TikTok, для виджета.

Запускается из .github/workflows/analytics.yml раз в несколько часов. Пишет:
  analytics/data.json     — свежий срез: аккаунты, ролики по сетям, сводка по видео;
  analytics/history.json  — по одной точке в день: подписчики и суммарные просмотры;
  analytics/views.json    — короткий файл для виджета: просмотры по каналам и по дням;
  analytics/tiktok.json   — последние известные просмотры каждого ролика TikTok.

Токены берёт те же, что publish.py, но только читает их и не продлевает,
чтобы не спорить с публикатором за token.enc / threads_token.enc.
Ошибка одной сети не мешает другим: её текст попадает в data.json и виден на дашборде.
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

import publish as P

ROOT = Path(__file__).parent
OUT = ROOT / "analytics"
TZ = P.TZ
LIMIT = 1000         # сколько последних роликов смотреть в каждой сети (итог должен быть по всем)
MATCH_WINDOW = 3 * 3600  # пост в сети относим к видео из posted/, если разница во времени меньше


def get(base, path, token, **params):
    r = requests.get(f"{base}/{path}", params={**params, "access_token": token}, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"{path}: {r.status_code} {r.text[:300]}")
    return r.json()


def paged(base, path, token, limit=LIMIT, **params):
    out, data = [], get(base, path, token, limit=min(limit, 50), **params)
    while True:
        out += data.get("data", [])
        nxt = data.get("paging", {}).get("next")
        if len(out) >= limit or not nxt:
            return out[:limit]
        r = requests.get(nxt, timeout=60)
        if r.status_code >= 400:
            return out[:limit]
        data = r.json()


def metrics(items):
    """Ответ /insights -> {метрика: число}."""
    res = {}
    for m in items:
        if "total_value" in m:
            v = m["total_value"].get("value")
        else:
            vals = m.get("values") or [{}]
            v = vals[-1].get("value")
        if isinstance(v, dict):  # например, реакции по типам
            v = sum(x for x in v.values() if isinstance(x, (int, float)))
        if isinstance(v, (int, float)):
            res[m["name"]] = v
    return res


def insights(base, path, token, wanted, **params):
    """Запросить метрики; если какая-то не поддерживается — по одной, пропуская лишние."""
    try:
        return metrics(get(base, path, token, metric=",".join(wanted), **params).get("data", []))
    except RuntimeError:
        res = {}
        for m in wanted:
            try:
                res.update(metrics(get(base, path, token, metric=m, **params).get("data", [])))
            except RuntimeError:
                pass
        return res


def series(base, path, token, metric, days=30, **params):
    """Дневной ряд метрики за последние days дней -> [[дата, значение], ...]."""
    until = datetime.now(timezone.utc)
    since = until - timedelta(days=days)
    data = get(base, path, token, metric=metric, period="day",
               since=int(since.timestamp()), until=int(until.timestamp()), **params).get("data", [])
    out = []
    for m in data:
        for v in m.get("values", []):
            if isinstance(v.get("value"), (int, float)):
                # end_time — конец дня, поэтому сам день на сутки раньше
                day = datetime.strptime(v["end_time"][:10], "%Y-%m-%d") - timedelta(days=1)
                out.append([day.strftime("%Y-%m-%d"), v["value"]])
    return out[:-1]  # последний день ещё не закончился — его цифра занижена


def first_line(text):
    for line in (text or "").splitlines():
        if line.strip():
            return line.strip()[:120]
    return ""


def ts(s):
    """'2026-12-19T13:00:05+0000' -> unix time."""
    return datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()


# ---------------------------------------------------------------- Instagram
def instagram():
    token = P.load_token()["token"]
    base = P.API
    me = get(base, "me", token, fields="user_id,username,name,followers_count,follows_count,media_count")
    uid = me["user_id"]
    acc = {"username": me.get("username"), "followers": me.get("followers_count"),
           "following": me.get("follows_count"), "posts": me.get("media_count")}
    notes = []
    try:
        until = datetime.now(timezone.utc)
        acc["last_28d"] = insights(base, f"{uid}/insights", token,
                                   ["views", "reach", "accounts_engaged", "total_interactions",
                                    "likes", "comments", "shares", "saves", "follows_and_unfollows"],
                                   period="day", metric_type="total_value",
                                   since=int((until - timedelta(days=28)).timestamp()),
                                   until=int(until.timestamp()))
    except RuntimeError as e:
        notes.append(f"итоги за 28 дней: {e}")
    for name in ("reach", "follower_count"):
        try:
            acc[f"daily_{name}"] = series(base, f"{uid}/insights", token, name)
        except RuntimeError as e:
            notes.append(f"{name} по дням: {e}"[:200])
    posts = []
    for m in paged(base, "me/media", token, fields="id,caption,media_type,media_product_type,"
                   "permalink,timestamp,like_count,comments_count"):
        ins = insights(base, f"{m['id']}/insights", token,
                       ["views", "reach", "saved", "shares", "total_interactions",
                        "ig_reels_avg_watch_time"])
        posts.append({
            "id": m["id"], "time": m["timestamp"], "title": first_line(m.get("caption")),
            "url": m.get("permalink"), "type": m.get("media_product_type") or m.get("media_type"),
            "views": ins.get("views"), "reach": ins.get("reach"),
            "likes": m.get("like_count"), "comments": m.get("comments_count"),
            "shares": ins.get("shares"), "saves": ins.get("saved"),
            "avg_watch_s": round(ins["ig_reels_avg_watch_time"] / 1000, 1)
            if ins.get("ig_reels_avg_watch_time") else None,
        })
    if posts and all(p["views"] is None for p in posts):
        notes.append("нет доступа к статистике роликов: токену нужно разрешение "
                     "instagram_business_manage_insights")
    return {"account": acc, "posts": posts, "notes": notes}


# ---------------------------------------------------------------- Facebook
def facebook():
    if not P.fb_enabled():
        raise RuntimeError("не настроен")
    page_id, name, token, _ = P.fb_target()
    base = P.FB_API
    pg = get(base, page_id, token, fields="name,followers_count,fan_count,link")
    acc = {"username": pg.get("name"), "followers": pg.get("followers_count"),
           "likes": pg.get("fan_count"), "url": pg.get("link")}
    notes = []
    posts = []
    reels = paged(base, f"{page_id}/video_reels", token,
                  fields="id,description,created_time,permalink_url,length")
    for v in reels:
        try:
            ins = metrics(get(base, f"{v['id']}/video_insights", token).get("data", []))
        except RuntimeError as e:
            ins = {}
            if not notes:
                notes.append("нет доступа к просмотрам роликов: токену нужно разрешение read_insights"
                             if "read_insights" in str(e) else f"статистика роликов: {e}"[:300])
        if "post_video_likes_by_reaction_type" not in ins:
            # лайки и комментарии видны и без read_insights
            try:
                eng = get(base, v["id"], token, fields="likes.summary(true).limit(0),comments.summary(true).limit(0)")
                ins["post_video_likes_by_reaction_type"] = eng.get("likes", {}).get("summary", {}).get("total_count")
                ins["comments"] = eng.get("comments", {}).get("summary", {}).get("total_count")
            except RuntimeError:
                pass
        url = v.get("permalink_url") or ""
        if url.startswith("/"):
            url = "https://www.facebook.com" + url
        posts.append({
            "id": v["id"], "time": v.get("created_time"), "title": first_line(v.get("description")),
            "url": url, "type": "REELS",
            "views": ins.get("blue_reels_play_count") or ins.get("fb_reels_total_plays"),
            "reach": ins.get("post_impressions_unique"),
            "likes": ins.get("post_video_likes_by_reaction_type"),
            "comments": ins.get("comments"), "shares": None, "saves": None,
            "avg_watch_s": round(ins["post_video_avg_time_watched"] / 1000, 1)
            if ins.get("post_video_avg_time_watched") else None,
        })
    return {"account": acc, "posts": posts, "notes": notes}


# ---------------------------------------------------------------- Threads
def threads():
    if not P.th_enabled():
        raise RuntimeError("не настроен")
    token = P.load_token(P.TH_TOKEN_FILE, "THREADS_TOKEN")["token"]  # без продления
    base = P.TH_API
    me = get(base, "me", token, fields="id,username")
    acc = {"username": me.get("username")}
    notes = []
    until = datetime.now(timezone.utc)
    rng = dict(since=int((until - timedelta(days=28)).timestamp()), until=int(until.timestamp()))
    try:
        tot = insights(base, "me/threads_insights", token,
                       ["views", "likes", "replies", "reposts", "quotes", "followers_count"], **rng)
        acc["followers"] = tot.pop("followers_count", None)
        acc["last_28d"] = tot
    except RuntimeError as e:
        notes.append(f"статистика профиля: {e}"[:300])
    try:
        acc["daily_views"] = series(base, "me/threads_insights", token, "views", days=28)
    except RuntimeError as e:
        notes.append(f"просмотры по дням: {e}"[:200])
    posts = []
    for t in paged(base, "me/threads", token, fields="id,text,timestamp,permalink,media_type"):
        ins = insights(base, f"{t['id']}/insights", token,
                       ["views", "likes", "replies", "reposts", "quotes", "shares"])
        posts.append({
            "id": t["id"], "time": t.get("timestamp"), "title": first_line(t.get("text")),
            "url": t.get("permalink"), "type": t.get("media_type"),
            "views": ins.get("views"), "reach": None, "likes": ins.get("likes"),
            "comments": ins.get("replies"), "shares": (ins.get("reposts") or 0) + (ins.get("shares") or 0)
            if ins else None, "saves": None, "avg_watch_s": None,
        })
    if posts and all(p["views"] is None for p in posts):
        notes.append("нет доступа к статистике постов: токену нужно разрешение threads_manage_insights")
    return {"account": acc, "posts": posts, "notes": notes}


# ---------------------------------------------------------------- YouTube и TikTok (для виджета)
TT_USER = "machovee_eng"


def youtube_views():
    """Сумма просмотров всех видео канала. Итог в statistics канала обновляется реже, поэтому по видео."""
    if not P.yt_enabled():
        raise RuntimeError("не настроен")
    head = {"Authorization": f"Bearer {P.yt_access_token()}"}

    def yt(path, **params):
        r = requests.get(f"https://www.googleapis.com/youtube/v3/{path}", params=params, headers=head, timeout=60)
        if r.status_code >= 400:
            raise RuntimeError(f"{path}: {r.status_code} {r.text[:300]}")
        return r.json()

    ch = yt("channels", part="contentDetails,snippet", mine="true")["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, page = [], None
    while True:
        d = yt("playlistItems", part="contentDetails", playlistId=uploads, maxResults=50,
               **({"pageToken": page} if page else {}))
        ids += [i["contentDetails"]["videoId"] for i in d["items"]]
        page = d.get("nextPageToken")
        if not page:
            break
    total = 0
    for i in range(0, len(ids), 50):
        for v in yt("videos", part="statistics", id=",".join(ids[i:i + 50]))["items"]:
            total += int(v["statistics"].get("viewCount", 0))
    print(f"youtube: {ch['snippet']['title']}, {len(ids)} видео, {total} просмотров")
    return total


def tiktok_views():
    """Сумма просмотров роликов TikTok с открытой страницы профиля.

    yt-dlp видит все ролики; если TikTok его не пустил, берём последние ~10 из виджета
    профиля, а у остальных оставляем прошлые цифры из tiktok.json.
    """
    file = OUT / "tiktok.json"
    seen = json.loads(file.read_text()) if file.exists() else {}
    fresh = {}
    r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "--dump-json",
                        f"https://www.tiktok.com/@{TT_USER}"], capture_output=True, text=True, timeout=240)
    for line in r.stdout.splitlines():
        v = json.loads(line)
        if isinstance(v.get("view_count"), int):
            fresh[str(v["id"])] = v["view_count"]
    full = bool(fresh) and r.returncode == 0
    print(f"tiktok: yt-dlp {len(fresh)} роликов", r.stderr.strip()[-300:])
    if not full:
        e = requests.get(f"https://www.tiktok.com/embed/@{TT_USER}", timeout=60,
                         headers={"User-Agent": "Mozilla/5.0"})
        m = re.search(r'<script id="__FRONTITY_CONNECT_STATE__"[^>]*>(.*?)</script>', e.text, re.S)
        for d in (json.loads(m.group(1))["source"]["data"].values() if m else []):
            for v in (d.get("videoList") or []) if isinstance(d, dict) else []:
                if isinstance(v.get("playCount"), int):
                    fresh[str(v["id"])] = v["playCount"]
        print(f"tiktok: embed {e.status_code}, всего {len(fresh)} роликов")
    if not fresh:
        raise RuntimeError("TikTok не отдал просмотры")
    if not full and not seen:
        raise RuntimeError("TikTok отдал только часть роликов")
    seen = fresh if full else {**seen, **fresh}
    file.write_text(json.dumps(seen, indent=1, sort_keys=True) + "\n")
    return sum(seen.values())


def widget(nets, now):
    """views.json: итог по каждому каналу и по одной точке в день (последние 60)."""
    file = OUT / "views.json"
    old = json.loads(file.read_text()) if file.exists() else {}
    days = old.get("days") or []
    last = {c["id"]: c for c in old.get("channels", [])}
    stamp = int(now.timestamp() * 1000)
    channels = []
    for cid in ("instagram", "youtube", "facebook", "tiktok", "threads"):
        prev = last.get(cid, {"id": cid, "views": None, "at": None})
        try:
            if cid == "youtube":
                views = youtube_views()
            elif cid == "tiktok":
                views = tiktok_views()
            else:
                d = nets[cid]
                known = [p["views"] for p in d["posts"] if p.get("views") is not None]
                if d.get("error") or not known:
                    raise RuntimeError(d.get("error") or "нет просмотров")
                views = sum(known)
            channels.append({"id": cid, "views": views, "at": stamp})
        except Exception as e:  # noqa: BLE001 — остаётся прошлая цифра с её временем
            print(f"виджет, {cid}: ошибка: {str(e)[:300]}")
            channels.append(prev)
    point = {"date": now.strftime("%Y-%m-%d"), **{c["id"]: c["views"] for c in channels}}
    days = [d for d in days if d["date"] != point["date"]] + [point]
    file.write_text(json.dumps({"updated": stamp, "channels": channels, "days": days[-60:]},
                               ensure_ascii=False, indent=1) + "\n")


# ---------------------------------------------------------------- сводка
def videos(nets):
    """Свести посты разных сетей к видео из posted/ по времени публикации."""
    out = []
    for f in sorted((ROOT / "posted").glob("*.txt")):
        m = re.match(r"(\d{4}-\d{2}-\d{2}_\d{4})_(.+)", f.stem)
        if not m:
            continue
        when = datetime.strptime(m.group(1), "%Y-%m-%d_%H%M").replace(tzinfo=TZ)
        out.append({"slug": m.group(2), "time": when.isoformat(),
                    "title": first_line(f.read_text(encoding="utf-8")), "nets": {}})
    for net, d in nets.items():
        for p in d.get("posts", []):
            if not p.get("time") or not out or (net == "threads" and p.get("type") != "VIDEO"):
                continue  # текстовые посты Threads к роликам не относятся
            t = ts(p["time"])
            # ролик выходит после запланированного времени — ищем ближайшее видео до него
            best = min(out, key=lambda v: abs(t - datetime.fromisoformat(v["time"]).timestamp()))
            if abs(t - datetime.fromisoformat(best["time"]).timestamp()) <= MATCH_WINDOW \
                    and net not in best["nets"]:
                best["nets"][net] = {k: p.get(k) for k in ("views", "likes", "comments", "url")}
    for v in out:
        v["views"] = sum((n.get("views") or 0) for n in v["nets"].values())
        v["likes"] = sum((n.get("likes") or 0) for n in v["nets"].values())
    return [v for v in out if v["nets"]]


def main():
    OUT.mkdir(exist_ok=True)
    now = datetime.now(TZ)
    nets = {}
    for name, fn in (("instagram", instagram), ("facebook", facebook), ("threads", threads)):
        try:
            nets[name] = fn()
            print(f"{name}: {len(nets[name]['posts'])} постов", *nets[name]["notes"], sep="\n  ")
        except Exception as e:  # noqa: BLE001 — сеть просто помечается ошибкой
            nets[name] = {"error": str(e)[:400], "account": {}, "posts": [], "notes": []}
            print(f"{name}: ошибка: {e}")
    data = {"updated": now.strftime("%Y-%m-%d %H:%M"), "tz": "UTC+5",
            "networks": nets, "videos": videos(nets)}
    (OUT / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")

    widget(nets, now)

    hist_file = OUT / "history.json"
    hist = json.loads(hist_file.read_text()) if hist_file.exists() else []
    point = {"date": now.strftime("%Y-%m-%d")}
    for name, d in nets.items():
        point[name] = {"followers": d["account"].get("followers"),
                       "views": sum((p.get("views") or 0) for p in d["posts"]),
                       "posts": len(d["posts"])}
    hist = [h for h in hist if h["date"] != point["date"]] + [point]
    hist_file.write_text(json.dumps(hist, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
