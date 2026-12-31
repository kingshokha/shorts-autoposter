"""Публикует в Instagram (и в Facebook, если заданы секреты) одно видео из очереди,
время которого уже наступило.

Очередь: queue/<YYYY-MM-DD_HHMM>_<название>.mp4 + такой же .txt с подписью.
Время в имени файла — по Душанбе (UTC+5). После публикации пара файлов
переезжает в posted/.

Токен: при первом запуске берётся из секрета IG_TOKEN, потом хранится
зашифрованным в token.enc (ключ — секрет IG_TOKEN_KEY) и сам продлевается
раз в неделю, так что 60-дневный срок не наступает.

Facebook: Reels на странице, в названии которой есть FB_PAGE_NAME (по умолчанию
«machovee»). Секрет FB_PAGE_TOKEN — токен страницы или долгоживущий токен
пользователя: из него токен страницы берётся сам. Нет секрета — Facebook пропускается. Ошибка Facebook не мешает
Instagram и наоборот: текст ошибки кладётся в failed/<видео>.facebook.error.txt.

YouTube: Shorts на канале. Секрет YT_TOKEN — JSON с client_id, client_secret и
refresh_token проекта Google. Если есть yt_token.enc (кладёт yt_connect.py), вход
в канал берётся оттуда, а из секрета — только client_id и client_secret. Нет секрета —
YouTube пропускается. Ошибки — в failed/<видео>.youtube.error.txt.

Threads: видео-пост в профиле Threads. Сейчас на паузе (TH_VIDEO = False), но токен
всё равно проверяется и продлевается здесь: он нужен и аналитике. Секрет THREADS_TOKEN (долгоживущий токен
Threads). Дальше он, как и токен Instagram, хранится зашифрованным в
threads_token.enc и продлевается раз в неделю. Нет секрета и файла — Threads
пропускается. Ошибки — в failed/<видео>.threads.error.txt.

TikTok: через Buffer (buffer.com). Свой API TikTok не публикует открытые ролики из
приложений, сделанных только для своих аккаунтов, а Buffer такую проверку прошёл.
Секрет BUFFER_API_KEY — личный ключ Buffer, к которому подключён TikTok. Нет
секрета — TikTok пропускается. Ошибки — в failed/<видео>.tiktok.error.txt.
"""
import base64
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

API = "https://graph.instagram.com/v24.0"
RUPLOAD = "https://rupload.facebook.com/ig-api-upload/v24.0"
TZ = timezone(timedelta(hours=5))
ROOT = Path(__file__).parent
QUEUE, POSTED = ROOT / "queue", ROOT / "posted"
TOKEN_FILE = ROOT / "token.enc"
KEY = os.environ["IG_TOKEN_KEY"]
REPO = os.environ.get("GITHUB_REPOSITORY", "kingshokha/shorts-autoposter")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
FB_API = "https://graph.facebook.com/v24.0"
FB_RUPLOAD = "https://rupload.facebook.com/video-upload/v24.0"
FB_PAGE_ID = os.environ.get("FB_PAGE_ID", "").strip()
FB_TOKEN = os.environ.get("FB_PAGE_TOKEN", "").strip()
# на какую страницу публиковать: часть названия, без учёта регистра и пробелов
FB_PAGE_NAME = (os.environ.get("FB_PAGE_NAME", "").strip() or "machovee")
YT_TOKEN = os.environ.get("YT_TOKEN", "").strip()  # JSON: client_id, client_secret, refresh_token
YT_TOKEN_FILE = ROOT / "yt_token.enc"
TH_API = "https://graph.threads.net/v1.0"
TH_TOKEN_FILE = ROOT / "threads_token.enc"
TH_TEXT_LIMIT = 500
BUFFER_API = "https://api.buffer.com"
BUFFER_UPLOAD = "https://uploads.buffer.com/uploads"
BUFFER_KEY = os.environ.get("BUFFER_API_KEY", "").strip()
TT_TEXT_LIMIT = 2200
TH_VIDEO = False  # ролики в Threads на паузе; True — включить снова


def openssl(args, data):
    return subprocess.run(
        ["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-a", "-A",
         "-pass", "env:IG_TOKEN_KEY", *args],
        input=data, capture_output=True, check=True, text=True).stdout


def load_token(path=TOKEN_FILE, env="IG_TOKEN"):
    if path.exists():
        return json.loads(openssl(["-d"], path.read_text().strip() + "\n"))
    return {"token": os.environ[env].strip(), "refreshed": 0}


def save_token(t, path=TOKEN_FILE):
    path.write_text(openssl([], json.dumps(t)) + "\n")


def api(method, path, **kw):
    r = requests.request(method, f"{API}/{path}", timeout=120, **kw)
    if r.status_code >= 400:
        sys.exit(f"Ошибка API {path}: {r.status_code} {r.text}")
    return r.json()


def refresh_if_needed(t):
    if time.time() - t["refreshed"] < 7 * 86400:
        return t
    r = requests.get(f"{API.rsplit('/', 1)[0]}/refresh_access_token",
                     params={"grant_type": "ig_refresh_token", "access_token": t["token"]},
                     timeout=60)
    if r.ok:
        t = {"token": r.json()["access_token"], "refreshed": time.time()}
        print("Токен продлён")
    else:
        print("Не удалось продлить токен:", r.text)
    save_token(t)
    return t


def due_video():
    now = datetime.now(TZ)
    for mp4 in sorted(QUEUE.glob("*.mp4")):
        try:
            when = datetime.strptime(mp4.name[:15], "%Y-%m-%d_%H%M").replace(tzinfo=TZ)
        except ValueError:
            continue
        if when <= now:
            return mp4
    return None


def wait_ready(cid, token):
    for _ in range(60):
        st = api("GET", cid, params={"fields": "status_code,status", "access_token": token})
        if st.get("status_code") == "FINISHED":
            return True
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            print("Контейнер не готов:", st)
            return False
        time.sleep(10)
    return False


def create_container(mp4, caption, uid, token):
    """Сначала прямая загрузка файла, если не вышло — по ссылке на raw GitHub."""
    try:
        c = api("POST", f"{uid}/media", data={
            "media_type": "REELS", "upload_type": "resumable",
            "caption": caption, "access_token": token})
        size = mp4.stat().st_size
        r = requests.post(f"{RUPLOAD}/{c['id']}", data=mp4.read_bytes(), timeout=600, headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)})
        r.raise_for_status()
        if wait_ready(c["id"], token):
            return c["id"]
    except (SystemExit, requests.RequestException) as e:
        print("Прямая загрузка не удалась, пробую ссылку:", e)
    url = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/queue/{mp4.name}"
    c = api("POST", f"{uid}/media", data={
        "media_type": "REELS", "video_url": url, "caption": caption, "access_token": token})
    if not wait_ready(c["id"], token):
        sys.exit("Instagram не обработал видео")
    return c["id"]


# ---------------------------------------------------------------- Facebook
def fb_enabled():
    return bool(FB_TOKEN)


def fb_api(method, path, **kw):
    r = requests.request(method, f"{FB_API}/{path}", timeout=120, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"Facebook {path}: {r.status_code} {r.text}")
    return r.json()


def _norm(name):
    return "".join(str(name).lower().split())


def fb_target():
    """Найти страницу для публикации и её токен.

    В секрете FB_PAGE_TOKEN может лежать токен страницы или токен пользователя.
    Из токена пользователя токен страницы берётся через /me/accounts (если токен
    пользователя долгоживущий, токен страницы получается бессрочным). Страница
    выбирается по названию (FB_PAGE_NAME, по умолчанию «machovee»), чтобы ролики
    не ушли на чужую страницу. Возвращает (id, название, токен, пояснение)."""
    want = _norm(FB_PAGE_NAME)
    me = fb_api("GET", "me", params={"fields": "id,name", "access_token": FB_TOKEN})
    try:  # у токена пользователя есть список страниц, у токена страницы — нет
        pages = fb_api("GET", "me/accounts", params={
            "fields": "id,name,access_token", "limit": 100, "access_token": FB_TOKEN}).get("data", [])
    except RuntimeError:
        if want not in _norm(me.get("name", "")):
            raise RuntimeError(f"в секрете токен страницы «{me.get('name')}», "
                               f"а нужна страница с «{FB_PAGE_NAME}» в названии")
        return me["id"], me.get("name"), FB_TOKEN, "токен страницы"
    for pg in pages:
        if want in _norm(pg.get("name", "")) and pg.get("access_token"):
            return pg["id"], pg["name"], pg["access_token"], f"токен страницы получен из токена пользователя {me.get('name')}"
    seen = ", ".join(pg.get("name", "?") for pg in pages) or "ни одной"
    raise RuntimeError(f"страница с «{FB_PAGE_NAME}» в названии не найдена; токен пользователя "
                       f"{me.get('name')} видит страницы: {seen}")


def fb_check():
    if not fb_enabled():
        return "не настроен"
    try:
        pid, name, _, how = fb_target()
        return f"ok: {name} (id {pid}); {how}"
    except (RuntimeError, requests.RequestException) as e:
        return f"ошибка: {e}"[:400]


def publish_facebook(mp4, caption):
    """Reels на странице: start -> загрузка файла -> finish (PUBLISHED)."""
    page_id, _, token, _ = fb_target()
    start = fb_api("POST", f"{page_id}/video_reels",
                   data={"upload_phase": "start", "access_token": token})
    vid = start["video_id"]
    size = mp4.stat().st_size
    r = requests.post(f"{FB_RUPLOAD}/{vid}", data=mp4.read_bytes(), timeout=600, headers={
        "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)})
    if r.status_code >= 400 or not r.json().get("success"):
        # запасной путь — пусть Facebook сам скачает файл из публичного репозитория
        url = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/queue/{mp4.name}"
        r = requests.post(f"{FB_RUPLOAD}/{vid}", timeout=600, headers={
            "Authorization": f"OAuth {token}", "file_url": url})
        if r.status_code >= 400 or not r.json().get("success"):
            raise RuntimeError(f"Facebook загрузка: {r.status_code} {r.text}")
    fb_api("POST", f"{page_id}/video_reels", data={
        "upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
        "description": caption, "access_token": token})
    # дождаться, пока Facebook обработает и опубликует ролик
    for _ in range(40):
        try:
            st = fb_api("GET", vid, params={"fields": "status", "access_token": token}).get("status", {})
        except RuntimeError as e:
            # сразу после finish Facebook иногда ещё не отдаёт видео — подождать и спросить снова
            print("Facebook: статус пока недоступен:", str(e)[:150], flush=True)
            time.sleep(15)
            continue
        if st.get("video_status") in ("error", "upload_failed", "expired"):
            raise RuntimeError(f"Facebook обработка: {json.dumps(st, ensure_ascii=False)}")
        pub = st.get("publishing_phase", {})
        if pub.get("status") == "error":
            raise RuntimeError(f"Facebook публикация: {json.dumps(st, ensure_ascii=False)}")
        if pub.get("status") in ("complete", "completed") or pub.get("publish_status") == "published":
            break
        time.sleep(15)
    return vid


# ---------------------------------------------------------------- YouTube
def yt_enabled():
    return bool(YT_TOKEN)


def yt_access_token():
    """Access token по refresh token: сначала из yt_token.enc, затем из секрета."""
    t = json.loads(YT_TOKEN)
    saved = []
    if YT_TOKEN_FILE.exists():
        saved.append(load_token(YT_TOKEN_FILE)["token"])
    error = "нет refresh_token"
    for refresh in [*saved, t.get("refresh_token")]:
        if not refresh:
            continue
        r = requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
            "client_id": t["client_id"], "client_secret": t["client_secret"],
            "refresh_token": refresh, "grant_type": "refresh_token"})
        if r.status_code < 400:
            return r.json()["access_token"]
        error = f"{r.status_code} {r.text[:300]}"
    raise RuntimeError(f"YouTube токен: {error}")


def yt_check():
    if not yt_enabled():
        return "не настроен"
    try:
        yt_access_token()
        return "ok: токен действует"
    except (RuntimeError, requests.RequestException, ValueError, KeyError) as e:
        return f"ошибка: {e}"[:300]


def yt_meta(caption):
    """Заголовок — первая строка подписи (до 100 символов), описание — вся подпись,
    теги — хэштеги. Угловые скобки YouTube не принимает."""
    clean = caption.replace("<", "").replace(">", "")
    lines = [l.strip() for l in clean.splitlines() if l.strip()]
    title = next((l for l in lines if not l.startswith("#")), "What is this called?")
    if "#shorts" not in clean.lower():
        title = f"{title} #shorts" if len(title) <= 92 else title
    title = title[:100]
    tags, total = [], 0
    for w in clean.split():
        if w.startswith("#") and len(w) > 1:
            tag = w[1:].strip(".,!?")
            if tag and tag not in tags and total + len(tag) + 1 <= 450:
                tags.append(tag)
                total += len(tag) + 1
    return title, clean[:4900], tags


def publish_youtube(mp4, caption):
    """Shorts: вертикальное видео до 3 минут YouTube сам относит к Shorts."""
    token = yt_access_token()
    title, desc, tags = yt_meta(caption)
    size = mp4.stat().st_size
    meta = {"snippet": {"title": title, "description": desc, "tags": tags, "categoryId": "27"},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}
    r = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        json=meta, timeout=60, headers={
            "Authorization": f"Bearer {token}", "X-Upload-Content-Type": "video/mp4",
            "X-Upload-Content-Length": str(size)})
    if r.status_code >= 400 or "Location" not in r.headers:
        raise RuntimeError(f"YouTube начало загрузки: {r.status_code} {r.text[:300]}")
    up = requests.put(r.headers["Location"], data=mp4.read_bytes(), timeout=900, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "video/mp4"})
    if up.status_code >= 400:
        raise RuntimeError(f"YouTube загрузка: {up.status_code} {up.text[:300]}")
    v = up.json()
    privacy = v.get("status", {}).get("privacyStatus")
    if privacy and privacy != "public":
        # непроверенный проект Google: YouTube блокирует видео как приватное
        raise RuntimeError(f"YouTube загрузил видео {v.get('id')}, но оно «{privacy}» — проекту Google нужен аудит")
    return v["id"]


# ---------------------------------------------------------------- Threads
def th_enabled():
    return TH_TOKEN_FILE.exists() or bool(os.environ.get("THREADS_TOKEN", "").strip())


def th_api(method, path, **kw):
    r = requests.request(method, f"{TH_API}/{path}", timeout=120, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"Threads {path}: {r.status_code} {r.text}")
    return r.json()


def th_token():
    """Токен Threads: из файла или секрета; раз в неделю продлевается (срок 60 дней)."""
    t = load_token(TH_TOKEN_FILE, "THREADS_TOKEN")
    if time.time() - t["refreshed"] >= 7 * 86400:
        r = requests.get(f"{TH_API.rsplit('/', 1)[0]}/refresh_access_token",
                         params={"grant_type": "th_refresh_token", "access_token": t["token"]},
                         timeout=60)
        if r.ok:
            t = {"token": r.json()["access_token"], "refreshed": time.time()}
            print("Threads: токен продлён", flush=True)
        else:
            # свежий токен (моложе суток) продлить нельзя — повторим через сутки
            print("Threads: не удалось продлить токен:", r.text, flush=True)
            t["refreshed"] = time.time() - 6 * 86400
        save_token(t, TH_TOKEN_FILE)
    return t["token"]


def th_check():
    if not th_enabled():
        return "не настроен"
    try:
        me = th_api("GET", "me", params={"fields": "username", "access_token": th_token()})
        return f"ok: {me.get('username')}"
    except (RuntimeError, requests.RequestException, KeyError) as e:
        return f"ошибка: {e}"[:300]


def threads_text(caption):
    """У Threads лимит 500 символов и одна тема на пост: убираем строки с хэштегами,
    первый хэштег оставляем темой."""
    lines, tags = [], []
    for line in caption.splitlines():
        words = line.split()
        if words and all(w.startswith("#") for w in words):
            tags += words
        else:
            lines.append(line)
    text = "\n".join(lines).strip()
    tag = f"\n\n{tags[0]}" if tags else ""
    if len(text) + len(tag) > TH_TEXT_LIMIT:
        text = text[:TH_TEXT_LIMIT - len(tag) - 1].rstrip() + "…"
    return text + tag


def publish_threads(mp4, caption):
    """Видео-пост: контейнер по публичной ссылке -> дождаться обработки -> опубликовать."""
    token = th_token()
    url = f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/queue/{mp4.name}"
    c = th_api("POST", "me/threads", data={
        "media_type": "VIDEO", "video_url": url, "text": threads_text(caption),
        "access_token": token})
    for _ in range(60):
        time.sleep(10)
        st = th_api("GET", c["id"], params={"fields": "status,error_message", "access_token": token})
        if st.get("status") == "FINISHED":
            break
        if st.get("status") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Threads обработка: {json.dumps(st, ensure_ascii=False)}")
    else:
        raise RuntimeError("Threads не обработал видео за 10 минут")
    res = th_api("POST", "me/threads_publish", data={"creation_id": c["id"], "access_token": token})
    return res["id"]


# ---------------------------------------------------------------- TikTok (Buffer)
def tt_enabled():
    return bool(BUFFER_KEY)


def buffer_api(query, variables=None):
    r = requests.post(BUFFER_API, timeout=120, json={"query": query, "variables": variables or {}},
                      headers={"Authorization": f"Bearer {BUFFER_KEY}"})
    if r.status_code >= 400:
        raise RuntimeError(f"Buffer: {r.status_code} {r.text[:300]}")
    d = r.json()
    if d.get("errors"):
        raise RuntimeError(f"Buffer: {json.dumps(d['errors'], ensure_ascii=False)[:300]}")
    return d["data"]


def tt_channel():
    """Канал TikTok в Buffer: (id организации, id канала, имя). Канал должен быть один,
    иначе непонятно, куда публиковать."""
    found = []
    for org in buffer_api("query { account { organizations { id } } }")["account"]["organizations"]:
        channels = buffer_api(
            "query($org: OrganizationId!) { channels(input: {organizationId: $org}) "
            "{ id name service isDisconnected isLocked } }", {"org": org["id"]})["channels"]
        found += [(org["id"], c) for c in channels if c["service"].lower() == "tiktok"]
    if len(found) != 1:
        names = ", ".join(c["name"] for _, c in found) or "ни одного"
        raise RuntimeError(f"в Buffer нужен ровно один аккаунт TikTok, а подключено: {names}")
    org_id, c = found[0]
    if c["isDisconnected"] or c["isLocked"]:
        raise RuntimeError(f"аккаунт TikTok {c['name']} отключён в Buffer, его надо подключить заново")
    return org_id, c["id"], c["name"]


def tt_check():
    if not tt_enabled():
        return "не настроен"
    try:
        return f"ok: {tt_channel()[2]}"
    except (RuntimeError, requests.RequestException, ValueError, KeyError, TypeError) as e:
        return f"ошибка: {e}"[:300]


def tt_upload(mp4, org_id):
    """Загрузить файл в Buffer и дождаться обработки. Возвращает id файла."""
    def b64(v):
        return base64.b64encode(v.encode()).decode()
    data = mp4.read_bytes()
    r = requests.post(BUFFER_UPLOAD, data=data, timeout=600, headers={
        "Authorization": f"Bearer {BUFFER_KEY}", "Tus-Resumable": "1.0.0",
        "Content-Type": "application/offset+octet-stream", "Upload-Length": str(len(data)),
        "Upload-Metadata": f"filename {b64(mp4.name)},organizationId {b64(org_id)}"})
    if r.status_code >= 400:
        raise RuntimeError(f"Buffer загрузка: {r.status_code} {r.text[:300]}")
    return r.json()["id"]


def publish_tiktok(mp4, caption):
    """Публикация сразу. Возвращает (id поста, подтвердил ли Buffer выход ролика).

    Создание поста не повторяется: после обрыва связи пост мог уже уйти, и повтор
    дал бы дубль."""
    org_id, channel_id, _ = tt_channel()
    asset = tt_upload(mp4, org_id)
    res = buffer_api(
        "mutation($input: CreatePostInput!) { createPost(input: $input) { "
        "... on PostActionSuccess { post { id } } ... on MutationError { message } } }",
        {"input": {"channelId": channel_id, "text": caption[:TT_TEXT_LIMIT],
                   "schedulingType": "automatic", "mode": "shareNow",
                   "assets": [{"video": {"id": asset}}]}})["createPost"]
    if not res.get("post"):
        raise RuntimeError(f"Buffer не принял пост: {res.get('message')}")
    pid = res["post"]["id"]
    for _ in range(40):
        time.sleep(15)
        try:
            post = buffer_api("query($id: PostId!) { post(input: {id: $id}) "
                              "{ status error { message } } }", {"id": pid})["post"]
        except (RuntimeError, requests.RequestException, ValueError) as e:
            print("TikTok: статус пока недоступен:", str(e)[:200], flush=True)
            continue
        if post["status"].lower() == "sent":
            return pid, True
        if post["status"].lower() == "error":
            raise RuntimeError(f"TikTok: {(post.get('error') or {}).get('message')}")
    return pid, False


FAILED = ROOT / "failed"
MAX_RUN = 5.5 * 3600  # GitHub обрывает задание через 6 часов


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def sync(message=None):
    """Закоммитить свои изменения и подтянуть новые видео из репозитория."""
    paths = [p for p in ("queue", "posted", "failed", "token.enc", "threads_token.enc", "status.json")
             if (ROOT / p).exists()]
    git("add", "-A", *paths)
    if message and git("diff", "--cached", "--quiet").returncode:
        git("commit", "-m", message)
    git("pull", "--rebase", "--autostash", "-q")
    if message:
        git("push", "-q")


def video_time(mp4):
    try:
        return datetime.strptime(mp4.name[:15], "%Y-%m-%d_%H%M").replace(tzinfo=TZ)
    except ValueError:
        return None


def next_time():
    times = [video_time(m) for m in QUEUE.glob("*.mp4") if video_time(m)]
    return min(times) if times else None


def nap(seconds, step=300):
    """Спать до следующего ролика, раз в 5 минут подтягивая очередь. True — если за это
    время добавили ролик на более раннее время (или ближайший убрали) и план надо пересчитать."""
    planned, end = next_time(), time.time() + seconds
    while (left := end - time.time()) > 0:
        time.sleep(min(step, left))
        if end - time.time() > 0:
            git("pull", "--rebase", "--autostash", "-q")
            if next_time() != planned:
                return True
    return False


def publish(mp4, uid, token):
    """Опубликовать во все настроенные сети. Возвращает строку с итогом для коммита."""
    txt = mp4.with_suffix(".txt")
    caption = txt.read_text(encoding="utf-8").strip() if txt.exists() else ""
    print("Публикую:", mp4.name, flush=True)
    results = {}

    def fail(net, e):
        print(f"{net}: не удалось опубликовать:", e, flush=True)
        FAILED.mkdir(exist_ok=True)
        suffix = "" if net == "instagram" else f".{net}"
        (FAILED / f"{mp4.stem}{suffix}.error.txt").write_text(str(e), encoding="utf-8")
        results[net] = "ошибка"

    try:
        cid = create_container(mp4, caption, uid, token)
        res = api("POST", f"{uid}/media_publish", data={"creation_id": cid, "access_token": token})
        print("Instagram: опубликовано, media id:", res["id"], flush=True)
        results["instagram"] = "ok"
    except (SystemExit, Exception) as e:
        fail("instagram", e)

    if (ROOT / "fb_queue" / f"{mp4.stem}.posted").exists():
        print("Facebook: ролик уже опубликован через fb_queue, пропускаю", flush=True)
        results["facebook"] = "уже опубликован"
    elif fb_enabled():
        try:
            vid = publish_facebook(mp4, caption)
            print("Facebook: опубликовано, video id:", vid, flush=True)
            results["facebook"] = "ok"
        except Exception as e:
            fail("facebook", e)

    if yt_enabled():
        try:
            yid = publish_youtube(mp4, caption)
            print("YouTube: опубликовано, https://youtube.com/shorts/" + yid, flush=True)
            results["youtube"] = "ok"
        except Exception as e:
            fail("youtube", e)

    if TH_VIDEO and th_enabled():
        try:
            tid = publish_threads(mp4, caption)
            print("Threads: опубликовано, id:", tid, flush=True)
            results["threads"] = "ok"
        except Exception as e:
            fail("threads", e)

    if tt_enabled():
        try:
            pid, sent = publish_tiktok(mp4, caption)
            print("TikTok:", "опубликовано" if sent else "отправлено, выход не подтверждён",
                  "— id в Buffer:", pid, flush=True)
            results["tiktok"] = "ok" if sent else "отправлен, не подтверждён"
        except Exception as e:
            fail("tiktok", e)

    # Видео удаляем, чтобы репозиторий не разрастался; подпись оставляем как журнал
    dest = POSTED if "ok" in results.values() else FAILED
    dest.mkdir(exist_ok=True)
    if txt.exists():
        shutil.move(txt, dest / txt.name)
    mp4.unlink()
    return ", ".join(f"{k} {v}" for k, v in results.items())


def main():
    start = time.time()
    t = refresh_if_needed(load_token())
    token = t["token"]
    me = api("GET", "me", params={"fields": "user_id,username", "access_token": token})
    print("Аккаунт:", me.get("username"), flush=True)
    fb_status = fb_check()
    print("Facebook:", fb_status, flush=True)
    th_status = th_check()
    print("Threads:", th_status, flush=True)
    yt_status = yt_check()
    print("YouTube:", yt_status, flush=True)
    tt_status = tt_check()
    print("TikTok:", tt_status, flush=True)
    while True:
        sync()
        queue = [m for m in sorted(QUEUE.glob("*.mp4")) if video_time(m)]
        (ROOT / "status.json").write_text(json.dumps({
            "account": me.get("username"),
            "checked": datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
            "queue": len(queue),
            "facebook": fb_status,
            "threads": th_status,
            "youtube": yt_status,
            "tiktok": tt_status,
        }, ensure_ascii=False, indent=1) + "\n")
        if not queue:
            sync("Instagram: очередь пуста")
            print("Очередь пуста, выхожу")
            return
        now = datetime.now(TZ)
        due = [m for m in queue if video_time(m) <= now]
        if due:
            summary = publish(due[0], me["user_id"], token)
            sync(f"Публикация {due[0].stem}: {summary}")
            continue
        wait = (min(video_time(m) for m in queue) - now).total_seconds() + 30
        left = MAX_RUN - (time.time() - start)
        if wait > left:
            # Время задания кончается — досыпаем и запускаем себя заново
            if nap(max(left, 0)):
                continue
            sync("Instagram: продолжение")
            r = subprocess.run(["gh", "workflow", "run", "instagram.yml", "--ref", BRANCH],
                               cwd=ROOT, capture_output=True, text=True)
            print("Перезапуск:", r.returncode, r.stdout, r.stderr)
            return
        print(f"Следующее видео через {wait / 60:.0f} мин", flush=True)
        sync("Instagram: обновить статус")
        nap(wait)


if __name__ == "__main__":
    main()
