"""Подключение канала YouTube без новых секретов (workflow «YouTube connect»).

Без кода печатает ссылку для входа в Google. С кодом (или адресом страницы, на
которую вернул Google) получает refresh token и кладёт его зашифрованным в
yt_token.enc: publish.py берёт вход оттуда. client_id и client_secret — из
секрета YT_TOKEN. Код читается из файла события, чтобы не попасть в журнал.
"""
import json
import os
import subprocess
import sys
import time
from urllib.parse import parse_qs, unquote, urlencode, urlparse

import requests

import publish as p

REDIRECT = "https://developers.google.com/oauthplayground"
SCOPES = ("https://www.googleapis.com/auth/youtube.upload "
          "https://www.googleapis.com/auth/youtube.readonly")


def link(client_id):
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
        "client_id": client_id, "redirect_uri": REDIRECT, "response_type": "code",
        "scope": SCOPES, "access_type": "offline", "prompt": "consent"})


def parse_code(text):
    text = text.strip()
    if "code=" in text:
        query = urlparse(text).query or text
        return parse_qs(query)["code"][0]
    return unquote(text)


def main():
    creds = json.loads(p.YT_TOKEN)
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        code = ((json.load(f).get("inputs") or {}).get("code") or "").strip()
    if not code:
        print("Ссылка для входа:", link(creds["client_id"]))
        return
    r = requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
        "client_id": creds["client_id"], "client_secret": creds["client_secret"],
        "code": parse_code(code), "redirect_uri": REDIRECT, "grant_type": "authorization_code"})
    t = r.json()
    if r.status_code >= 400:
        sys.exit(f"Google не принял код: {r.status_code} {t.get('error')} {t.get('error_description')}")
    if "youtube.upload" not in t.get("scope", ""):
        sys.exit(f"Нет разрешения на загрузку видео, выдано: {t.get('scope')}")
    if not t.get("refresh_token"):
        sys.exit("Google не выдал refresh token")
    print("Срок refresh token, секунд:", t.get("refresh_token_expires_in", "не ограничен"))
    ch = requests.get("https://www.googleapis.com/youtube/v3/channels", timeout=60,
                      params={"part": "snippet", "mine": "true"},
                      headers={"Authorization": f"Bearer {t['access_token']}"})
    names = [c["snippet"]["title"] for c in ch.json().get("items", [])] if ch.ok else []
    print("Канал:", ", ".join(names) or f"не удалось узнать ({ch.status_code})")
    p.save_token({"token": t["refresh_token"], "refreshed": time.time()}, p.YT_TOKEN_FILE)
    for cmd in (["add", p.YT_TOKEN_FILE.name], ["commit", "-qm", "YouTube: канал подключён"],
                ["pull", "--rebase", "-q"], ["push", "-q"]):
        subprocess.run(["git", *cmd], cwd=p.ROOT, check=True)
    print("Готово")


if __name__ == "__main__":
    main()
