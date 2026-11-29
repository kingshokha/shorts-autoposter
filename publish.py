"""Публикует в Instagram одно видео из очереди, время которого уже наступило.

Очередь: queue/<YYYY-MM-DD_HHMM>_<название>.mp4 + такой же .txt с подписью.
Время в имени файла — по Душанбе (UTC+5). После публикации пара файлов
переезжает в posted/.

Токен: при первом запуске берётся из секрета IG_TOKEN, потом хранится
зашифрованным в token.enc (ключ — секрет IG_TOKEN_KEY) и сам продлевается
раз в неделю, так что 60-дневный срок не наступает.
"""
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


def openssl(args, data):
    return subprocess.run(
        ["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-a", "-A",
         "-pass", "env:IG_TOKEN_KEY", *args],
        input=data, capture_output=True, check=True, text=True).stdout


def load_token():
    if TOKEN_FILE.exists():
        return json.loads(openssl(["-d"], TOKEN_FILE.read_text().strip() + "\n"))
    return {"token": os.environ["IG_TOKEN"], "refreshed": 0}


def save_token(t):
    TOKEN_FILE.write_text(openssl([], json.dumps(t)) + "\n")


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


def main():
    t = refresh_if_needed(load_token())
    token = t["token"]
    uid = api("GET", "me", params={"fields": "user_id,username", "access_token": token})
    (ROOT / "status.json").write_text(json.dumps({
        "account": uid.get("username"),
        "checked": datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
        "queue": len(list(QUEUE.glob("*.mp4"))),
    }, ensure_ascii=False, indent=1) + "\n")
    mp4 = due_video()
    if not mp4:
        print("Аккаунт:", uid.get("username"), "| нет видео, время которых наступило")
        return
    txt = mp4.with_suffix(".txt")
    caption = txt.read_text(encoding="utf-8").strip() if txt.exists() else ""
    print("Аккаунт:", uid.get("username"), "| видео:", mp4.name)
    cid = create_container(mp4, caption, uid["user_id"], token)
    res = api("POST", f"{uid['user_id']}/media_publish",
              data={"creation_id": cid, "access_token": token})
    print("Опубликовано, media id:", res["id"])
    # Видео удаляем, чтобы репозиторий не разрастался; подпись оставляем как журнал
    if txt.exists():
        shutil.move(txt, POSTED / txt.name)
    mp4.unlink()


if __name__ == "__main__":
    main()
