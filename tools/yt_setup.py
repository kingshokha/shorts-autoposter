"""Настройка YouTube для shorts-autoposter.

Запуск на компьютере, в папке, где лежит client_secret.json проекта Google:
    python yt_setup.py

1. Проверяет старый токен (yt_token.pickle). Если он не действует — откроет
   браузер, чтобы войти в Google и разрешить загрузку видео.
2. Записывает client_id, client_secret и refresh_token в секрет YT_TOKEN
   репозитория kingshokha/shorts-autoposter через gh. Сами ключи на экран
   не выводятся.
"""
import json
import pickle
import subprocess
import sys
from pathlib import Path

try:
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
except ImportError:
    sys.exit("Нужны библиотеки Google: pip install google-auth google-auth-oauthlib")

HERE = Path(__file__).resolve().parent
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
REPO = "kingshokha/shorts-autoposter"
PICKLE = HERE / "yt_token.pickle"

creds = None
if PICKLE.exists():
    try:
        creds = pickle.load(open(PICKLE, "rb"))
        creds.refresh(Request())
        print("Старый токен YouTube действует.")
    except Exception as e:
        print("Старый токен не действует:", type(e).__name__, "— нужен новый вход в Google.")
        creds = None

if creds is None:
    flow = InstalledAppFlow.from_client_secrets_file(str(HERE / "client_secret.json"), SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    pickle.dump(creds, open(PICKLE, "wb"))
    print("Новый токен получен.")

if not creds.refresh_token:
    sys.exit("Google не выдал refresh_token. Запустите скрипт ещё раз.")

data = json.dumps({"client_id": creds.client_id, "client_secret": creds.client_secret,
                   "refresh_token": creds.refresh_token})
r = subprocess.run(["gh", "secret", "set", "YT_TOKEN", "-R", REPO],
                   input=data, text=True, capture_output=True)
if r.returncode == 0:
    print("Готово: секрет YT_TOKEN записан в GitHub.")
else:
    print("Не удалось записать секрет через gh:", r.stderr.strip())
    print("Проверьте, что gh установлен и выполнен вход: gh auth login")
