"""Публикует задания по английскому в Telegram-канал.

Запускается из .github/workflows/telegram.yml. Расписание — в config.json, время
по Душанбе (UTC+5). Расписание GitHub
пропускает большинство запусков, поэтому бот сам дежурит RUN_FOR, публикует посты
вовремя и в конце запускает себе смену. Расписание GitHub нужно, только чтобы
поднять бота, если цепочка оборвалась. Пропущенный пост догоняется в течение LATE.

Бот сбрасывает свою копию репозитория до origin/main: не запускай его там,
где есть несохранённые изменения.

Секреты: TG_BOT_TOKEN — токен от @BotFather, TG_CHANNEL — канал, например @machovee.

Задания лежат в items/<формат>.json. Новый формат = функция в FORMATS + такой файл.
Аудитория из разных стран: всё в постах только на простом английском.
config.json — {"время": [форматы]}: если форматов несколько, они чередуются.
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
from html import escape
from pathlib import Path

DIR = Path(__file__).resolve().parent
TZ = timezone(timedelta(hours=5))
RUN_FOR = timedelta(hours=5, minutes=30)  # предел GitHub — 6 часов
POLL = timedelta(minutes=5)  # как часто перечитывать config.json
RETRY = timedelta(minutes=15)  # пауза после отказа Telegram
LATE = timedelta(hours=2)


class Rejected(Exception):
    """Telegram точно не опубликовал пост, можно пробовать снова."""


def quiz(question, item):
    """Викторина с одним верным ответом: answer, wrong (список), why (пояснение)."""
    options = [item["answer"], *item["wrong"]]
    if len(question) > 300:
        raise ValueError("вопрос длиннее 300 символов")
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


def post(*lines):
    return "sendMessage", {"text": "\n".join(lines), "parse_mode": "HTML"}


def gap(item):
    if item["sentence"].count("___") != 1:
        raise ValueError("нужен ровно один пропуск ___")
    return quiz(f"🧩 Fill in the gap\n\n{item['sentence']}", item)


def mistake(item):
    """answer — предложение с ошибкой, wrong — правильные предложения."""
    return quiz("🔎 Find the mistake\n\nWhich sentence is NOT correct?", item)


def meaning(item):
    return quiz(f"📖 Guess the meaning\n\nWhat does “{item['word']}” mean?\n\n{item['example']}", item)


def idiom(item):
    return quiz(f"💬 Idiom\n\nWhat does “{item['idiom']}” mean?\n\n{item['example']}", item)


def emoji(item):
    return quiz(f"🤔 Guess the phrase\n\n{item['emoji']}", item)


def reply(item):
    return quiz(f"🗣 What is the best answer?\n\nA friend says: “{item['phrase']}”", item)


def word(item):
    return post("📘 <b>Word of the day</b>", "",
                f"{item['emoji']} <b>{escape(item['word'])}</b> {escape(item['ipa'])}", f"<i>{escape(item['pos'])}</i>", "",
                f"<b>Meaning:</b> {escape(item['meaning'])}", "",
                "<b>Examples:</b>", *(f"• {escape(e)}" for e in item["examples"]))


def confuse(item):
    lines = ["⚖️ <b>Don't mix them up</b>"]
    for x in item["words"]:
        lines += ["", f"<b>{escape(x['word'])}</b>: {escape(x['rule'])}", *(f"• {escape(e)}" for e in x["examples"])]
    return post(*lines)


def scramble(item):
    """Слова из answer вперемешку, ответ под спойлером."""
    words = re.findall(r"[\w'’]+", item["answer"])
    words = [w if w in item.get("keep", ["I"]) else w.lower() for w in words]
    mixed = words[:]
    while mixed == words:
        random.shuffle(mixed)
    return post("🔀 <b>Put the words in order</b>", "", escape(" / ".join(mixed)), "",
                f"Tap to see the answer: <tg-spoiler>{escape(item['answer'])}</tg-spoiler>")


FORMATS = {f.__name__: f for f in (gap, mistake, meaning, idiom, emoji, reply, word, confuse, scramble)}


def load(name):
    return json.loads((DIR / name).read_text(encoding="utf-8"))


def load_items(formats):
    return [(fmt, item) for fmt in formats for item in load(f"items/{fmt}.json")]


def next_format(formats, posted):
    """Форматы идут по очереди: тот, что не выходил дольше всех, при равенстве — первый в списке."""
    fmt_of = {item["id"]: fmt for fmt, item in load_items(formats)}
    last = {fmt_of[i]: slot[:16] for slot, i in sorted(posted.items()) if i in fmt_of}
    return min(formats, key=lambda f: last.get(f, ""))


def pick(items, posted):
    """Сначала то, что ещё не выходило; когда всё вышло — по второму кругу, начиная со старых."""
    history = [posted[k] for k in sorted(posted)]
    last = {item_id: n for n, item_id in enumerate(history)}
    return min(items, key=lambda x: (history.count(x[1]["id"]), last.get(x[1]["id"], -1), random.random()))


def next_slot(now, times, posted):
    """Ближайший невышедший пост не старше LATE."""
    slots = []
    for day in (-1, 0, 1):
        date = (now + timedelta(days=day)).strftime("%Y-%m-%d")
        for t in times:
            at = datetime.strptime(f"{date} {t}", "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
            if now - LATE <= at and f"{at:%Y-%m-%d %H:%M}" not in posted:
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


def sync():
    git("fetch", "-q", "origin", "main")
    git("reset", "-q", "--hard", "FETCH_HEAD")


def mark(slot, item_id, message):
    """Записывает в posted.json, что вышло в slot (None — убрать отметку), и отправляет в репозиторий.

    Рядом коммитят другие workflow, поэтому каждая попытка начинается со свежей копии.
    """
    for attempt in range(6):
        try:
            sync()
            posted = load("posted.json")
            if posted.get(slot) == item_id:
                return  # прошлая попытка дошла, хотя git ответил ошибкой
            if item_id is None:
                del posted[slot]
            else:
                posted[slot] = item_id
            text = json.dumps(posted, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
            (DIR / "posted.json").write_text(text, encoding="utf-8")
            git("add", "posted.json")
            git("commit", "-q", "-m", message)
            git("push", "-q", "origin", "HEAD:main")
            return
        except subprocess.CalledProcessError:
            if attempt == 5:
                raise
            time.sleep(2 * (attempt + 1))


def publish(slot, token, chat, formats):
    posted = load("posted.json")
    if slot in posted:
        print(f"{slot}: уже вышел", flush=True)
        return
    fmt, item = pick(load_items([next_format(formats, posted)]), posted)
    method, params = FORMATS[fmt](item)
    mark(slot, item["id"], f"Telegram: {slot}, {item['id']}")
    try:
        message = telegram(token, method, {"chat_id": chat, **params})
    except Rejected as e:
        mark(slot, None, f"Telegram: {slot} не вышел")
        sys.exit(f"Telegram отказал: {e}")
    except Exception as e:
        sys.exit(f"Непонятно, вышел ли пост ({type(e).__name__}). Проверь канал; повторять не буду, чтобы не было дубля.")
    print(f"{slot}: опубликован {item['id']}, сообщение {message['message_id']}", flush=True)


def duty(token, chat):
    """Дежурит RUN_FOR и публикует посты по расписанию. Возвращает False, если были ошибки."""
    until = datetime.now(TZ) + RUN_FOR
    code = (DIR / "bot.py").read_bytes()
    not_before = datetime.min.replace(tzinfo=TZ)
    ok = True
    while datetime.now(TZ) < until:
        try:
            sync()
            if (DIR / "bot.py").read_bytes() != code:
                print("Код бота обновился, передаю смену новой версии", flush=True)
                break
            config = load("config.json")
            at = next_slot(datetime.now(TZ), config, load("posted.json"))
            now = datetime.now(TZ)
            if at and now >= at and now >= not_before:
                publish(f"{at:%Y-%m-%d %H:%M}", token, chat, config[f"{at:%H:%M}"])
                continue
        except SystemExit as e:
            print(e, flush=True)
            ok = False
            not_before = datetime.now(TZ) + RETRY
            continue
        except subprocess.CalledProcessError as e:
            print(f"git не ответил: {e}", flush=True)
            at = None
        pause = POLL.total_seconds()
        if at and at > now:
            pause = min(pause, (at - datetime.now(TZ)).total_seconds())
        time.sleep(max(pause, 0))
    return ok


def relaunch():
    subprocess.run(["gh", "api", "-X", "POST",
                    f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/telegram.yml/dispatches",
                    "-f", "ref=main", "-F", "inputs[now]=false"], check=True)


def main():
    token = os.environ.get("TG_BOT_TOKEN", "").strip()
    chat = os.environ.get("TG_CHANNEL", "").strip()
    if not token or not chat:
        print("Нет секретов TG_BOT_TOKEN и TG_CHANNEL, пропускаю")
        return
    chat = channel(chat)

    if os.environ.get("POST_NOW") == "true":
        slot = f"{datetime.now(TZ):%Y-%m-%d %H:%M} вручную {os.environ.get('GITHUB_RUN_ID', '')}".strip()
        chosen = os.environ.get("POST_FORMATS", "").replace(",", " ").split()
        if not chosen:
            publish(slot, token, chat, list(dict.fromkeys(sum(load("config.json").values(), []))))
            return
        if unknown := set(chosen) - set(FORMATS):
            sys.exit(f"Нет таких форматов: {', '.join(sorted(unknown))}")
        errors = []
        for fmt in chosen:
            try:
                publish(f"{slot} {fmt}", token, chat, [fmt])
            except SystemExit as e:
                errors.append(f"{fmt}: {e}")
        if errors:
            sys.exit("\n".join(errors))
        return

    ok = duty(token, chat)
    relaunch()
    if not ok:
        sys.exit("За смену были ошибки, см. выше")


if __name__ == "__main__":
    main()
