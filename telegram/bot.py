"""Публикует задания по английскому в Telegram-канал.

Запускается из .github/workflows/telegram.yml. Время постов — в config.json,
по Душанбе (UTC+5). GitHub запускает расписание неточно, поэтому запуск, который
пришёл меньше чем за WAIT до поста, сам дожидается нужной минуты, а пропущенный
пост догоняется в течение LATE.

Секреты: TG_BOT_TOKEN — токен от @BotFather, TG_CHANNEL — канал, например @machovee.

Задания лежат в items/<формат>.json. Новый формат = функция в FORMATS + такой файл.
posted.json — что и когда вышло: {"2026-12-29 12:00": "gap-001"}. Отметка
сохраняется в репозиторий до отправки, чтобы пост не вышел дважды.
"""
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

DIR = Path(__file__).resolve().parent
TZ = timezone(timedelta(hours=5))
WAIT = timedelta(minutes=70)
LATE = timedelta(hours=2)


class Rejected(Exception):
    """Telegram точно не опубликовал пост, можно пробовать снова."""


def gap(item):
    """Пропущенное слово: викторина с одним верным ответом."""
    question = "🧩 Fill in the gap\n\n" + item["sentence"]
    options = [item["answer"], *item["wrong"]]
    if item["sentence"].count("___") != 1 or len(question) > 300:
        raise ValueError("нужен ровно один пропуск ___ и не больше 300 символов")
    if not 2 <= len(options) <= 10 or len(set(options)) != len(options) or not all(0 < len(o) <= 100 for o in options):
        raise ValueError("варианты: от 2 до 10, без повторов, до 100 символов")
    if len(item["why"]) > 200:
        raise ValueError("объяснение длиннее 200 символов")
    random.shuffle(options)
    return "sendPoll", {
        "type": "quiz",
        "question": question,
        "options": [{"text": o} for o in options],
        "correct_option_ids": [options.index(item["answer"])],
        "explanation": item["why"],
    }


FORMATS = {"gap": gap}


def load(name):
    return json.loads((DIR / name).read_text(encoding="utf-8"))


def load_items():
    return [(fmt, item) for fmt in FORMATS for item in load(f"items/{fmt}.json")]


def pick(items, posted):
    """Сначала то, что ещё не выходило; когда всё вышло — по второму кругу, начиная со старых."""
    history = [posted[k] for k in sorted(posted)]
    last = {item_id: n for n, item_id in enumerate(history)}
    return min(items, key=lambda x: (history.count(x[1]["id"]), last.get(x[1]["id"], -1), random.random()))


def next_slot(now, times, posted):
    """Ближайший невышедший пост от now-LATE до now+WAIT или None."""
    slots = []
    for day in (-1, 0, 1):
        date = (now + timedelta(days=day)).strftime("%Y-%m-%d")
        for t in times:
            at = datetime.strptime(f"{date} {t}", "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
            if now - LATE <= at <= now + WAIT and f"{at:%Y-%m-%d %H:%M}" not in posted:
                slots.append(at)
    return min(slots, default=None)


def channel(raw):
    """@name, name, t.me/name или числовой id."""
    raw = raw.strip()
    if re.fullmatch(r"-?\d+", raw):
        return int(raw)
    return "@" + re.sub(r"^(https?://)?t\.me/|^@", "", raw).strip("/")


def telegram(token, method, params):
    api = os.environ.get("TELEGRAM_API_BASE", "https://api.telegram.org")
    req = urllib.request.Request(f"{api}/bot{token}/{method}", json.dumps(params).encode(),
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)["result"]
    except urllib.error.HTTPError as e:
        try:
            answer = json.load(e)
        except ValueError:
            answer = {}
        if answer.get("ok") is False:
            raise Rejected(answer.get("description", f"HTTP {e.code}")) from None
        raise


def git(*args):
    subprocess.run(["git", *args], check=True, cwd=DIR)


def save(posted, message):
    """Сохраняет posted.json в репозиторий. Рядом коммитят другие workflow, поэтому с повторами."""
    text = json.dumps(posted, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    (DIR / "posted.json").write_text(text, encoding="utf-8")
    git("add", "posted.json")
    git("commit", "-q", "-m", message)
    for attempt in range(5):
        try:
            git("pull", "-q", "--rebase")
            git("push", "-q")
            return
        except subprocess.CalledProcessError:
            if attempt == 4:
                raise
            time.sleep(3 * (attempt + 1))


def publish(slot, token, chat):
    posted = load("posted.json")
    if slot in posted:
        print(f"{slot}: уже вышел")
        return
    fmt, item = pick(load_items(), posted)
    method, params = FORMATS[fmt](item)
    posted[slot] = item["id"]
    save(posted, f"Telegram: {slot}, {item['id']}")
    try:
        message = telegram(token, method, {"chat_id": chat, **params})
    except Rejected as e:
        del posted[slot]
        save(posted, f"Telegram: {slot} не вышел")
        sys.exit(f"Telegram отказал: {e}")
    except Exception as e:
        sys.exit(f"Непонятно, вышел ли пост ({type(e).__name__}). Проверь канал; повторять не буду, чтобы не было дубля.")
    print(f"{slot}: опубликован {item['id']}, сообщение {message['message_id']}")


def main():
    token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat = os.environ.get("TG_CHANNEL", "").strip()
    if not token or not chat:
        print("Нет секретов TG_BOT_TOKEN и TG_CHANNEL, пропускаю")
        return
    chat = channel(chat)

    if os.environ.get("POST_NOW") == "true":
        publish(f"{datetime.now(TZ):%Y-%m-%d %H:%M} вручную {os.environ.get('GITHUB_RUN_ID', '')}".strip(), token, chat)
        return

    at = next_slot(datetime.now(TZ), load("config.json")["times"], load("posted.json"))
    if at is None:
        print("Сейчас публиковать нечего")
        return
    pause = (at - datetime.now(TZ)).total_seconds()
    if pause > 0:
        print(f"Жду {at:%H:%M}", flush=True)
        time.sleep(pause)
        git("pull", "-q", "--rebase")
    publish(f"{at:%Y-%m-%d %H:%M}", token, chat)


if __name__ == "__main__":
    main()
