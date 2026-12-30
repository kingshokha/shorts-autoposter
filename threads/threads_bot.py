"""Публикует текстовые задания по английскому в Threads: опросы, «угадай слово», «найди ошибку» и другое.
Все посты только про изучение английского: общих опросов («сколько ты спишь?») быть не должно.

Запускается из .github/workflows/threads.yml. Устроен как Telegram-бот и берёт у него
общие части (telegram/bot.py): расписание, выбор задания, отметки в posted.json,
дежурство по 5,5 часа с передачей смены самому себе.

config.json — {"время": [форматы]}, время по Душанбе (UTC+5); если форматов несколько,
они чередуются. Пустой config.json {} ставит посты на паузу за 5 минут.
items/<формат>.json — задания. Когда все вышли, идут по второму кругу.
Всё в постах только на простом английском: аудитория из разных стран.

Токен — threads_token.enc, его продлевает publish.py. Ключ — секрет IG_TOKEN_KEY.
Верный ответ спрятан под спойлер в самом посте: у опросов Threads нет верного варианта.
"""
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DIR.parent / "telegram"))
import bot as base  # noqa: E402

base.DIR = DIR
LATE = timedelta(minutes=40)  # после простоя не вываливать пропущенные посты разом
API = os.environ.get("THREADS_API_BASE", "https://graph.threads.net/v1.0")
TOPIC = "Learn English"
LETTERS = "ABCD"


class Rejected(Exception):
    """Threads точно не опубликовал пост, можно пробовать снова."""


def make(text, hidden=None, options=None, after=""):
    """hidden — текст под спойлером, options — варианты опроса, after — строка в конце."""
    p = {"media_type": "TEXT", "topic_tag": TOPIC}
    if hidden:
        text += "\n\nTap to see the answer: "
        # Позиции Threads считает в символах Unicode: при UTF-16 отвечает «Out of Bounds»
        p["text_entities"] = json.dumps([{"entity_type": "SPOILER", "offset": len(text), "length": len(hidden)}])
        text += hidden
    text += after
    # Эмодзи Threads считает по байтам, поэтому меряем в байтах с запасом
    if len(text.encode()) > 500:
        raise ValueError("текст длиннее 500 байт")
    if options:
        if not 2 <= len(options) <= 4 or len(set(options)) != len(options) or not all(0 < len(o) <= 25 for o in options):
            raise ValueError("варианты: от 2 до 4, без повторов, до 25 символов")
        p["poll_attachment"] = json.dumps({f"option_{c.lower()}": o for c, o in zip(LETTERS, options)}, ensure_ascii=False)
    p["text"] = text
    return p


def quiz(question, item):
    """answer, wrong, why. Длинные варианты уходят в текст, а в опросе остаются буквы."""
    options = [item["answer"], *item["wrong"]]
    random.shuffle(options)
    if all(len(o) <= 25 for o in options):
        return make(question, f"{item['answer']}. {item['why']}".replace("?.", "?").replace("!.", "!").replace("..", "."), options)
    listed = "\n".join(f"{c}) {o}" for c, o in zip(LETTERS, options))
    letter = LETTERS[options.index(item["answer"])]
    return make(f"{question}\n\n{listed}", f"{letter}. {item['why']}", list(LETTERS[:len(options)]))


def gap(i):
    return quiz(f"🧩 Fill in the gap\n\n{i['sentence']}", i)


def mistake(i):
    return quiz("🔎 Find the mistake\n\nWhich sentence is NOT correct?", i)


def meaning(i):
    return quiz(f"📖 What does “{i['word']}” mean?\n\n{i['example']}", i)


def idiom(i):
    return quiz(f"💬 Idiom: “{i['idiom']}”\n\n{i['example']}\n\nWhat does it mean?", i)


def emoji(i):
    return quiz(f"🤔 Guess the phrase\n\n{i['emoji']}", i)


def reply(i):
    return quiz(f"🗣 A friend says: “{i['phrase']}”\n\nWhat is the best answer?", i)


def odd(i):
    return quiz("👀 Which one is different?\n\nThree of these go together. One does not.", i)


def spelling(i):
    return quiz("✍️ Which spelling is correct?", i)


def opposite(i):
    return quiz(f"↔️ What is the opposite of “{i['word']}”?", i)


def poll(i):
    return make(f"📊 {i['question']}", options=i["options"])


def fix(i):
    return make(f"🛠 Find the mistake and fix it\n\n❌ {i['sentence']}\n\nWrite the correct sentence in the comments 👇",
                f"{i['answer']} {i['why']}")


def guess(i):
    return make(f"🧠 Guess the word\n\n{i['clue']}\n\nIt starts with “{i['letter']}” and has {len(i['answer'])} letters. Write it in the comments 👇",
                i["answer"])


def scramble(i):
    words = re.findall(r"[\w'’]+", i["answer"])
    words = [w if w in i.get("keep", ["I"]) else w.lower() for w in words]
    mixed = words[:]
    while mixed == words:
        random.shuffle(mixed)
    return make(f"🔀 Put the words in order\n\n{' / '.join(mixed)}", i["answer"])


def question(i):
    return make(f"✏️ Practice: {i['topic']}\n\n{i['question']}\n\nStart like this: “{i['start']}”")


def word(i):
    examples = "\n".join(f"• {e}" for e in i["examples"])
    return make(f"📘 Word of the day\n\n{i['emoji']} {i['word']} {i['ipa']}, {i['pos']}\n\nMeaning: {i['meaning']}\n\n{examples}"
                f"\n\nNow you: write a sentence with “{i['word']}” 👇")


def confuse(i):
    blocks = [f"{x['word']}: {x['rule']}\n" + "\n".join(f"• {e}" for e in x["examples"]) for x in i["words"]]
    return make("⚖️ Don't mix them up\n\n" + "\n\n".join(blocks))


def upgrade(i):
    if i["kind"] == "phrases":
        return make(f"💡 Don't always say “{i['title']}”\n\nTry these:\n" + "\n".join(f"• {x}" for x in i["lines"]))
    lines = [f"{a} → {b}" for a, b in (x.split("=") for x in i["lines"])]
    return make(f"🚀 Better words: {i['title']}\n\n" + "\n".join(lines) + "\n\nWhich one is new for you?")


FORMATS = {f.__name__: f for f in (gap, mistake, meaning, idiom, emoji, reply, odd, spelling, opposite,
                                   poll, fix, guess, scramble, question, word, confuse, upgrade)}


def token():
    enc = (DIR.parent / "threads_token.enc").read_text().strip() + "\n"
    out = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-a", "-A",
                          "-pass", "env:IG_TOKEN_KEY"], input=enc, capture_output=True, check=True, text=True).stdout
    return json.loads(out)["token"]


def call(method, path, tok, **params):
    data = urllib.parse.urlencode({**params, "access_token": tok})
    url = f"{API}/{path}"
    req = urllib.request.Request(url, data.encode()) if method == "POST" else urllib.request.Request(f"{url}?{data}")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")[:500]
        if 400 <= e.code < 500:
            raise Rejected(f"{path}: {e.code} {body}") from None
        raise


def container(tok, params):
    """Черновик поста. Пока он не опубликован, любую ошибку можно спокойно повторить."""
    try:
        cid = call("POST", "me/threads", tok, **params)["id"]
        for _ in range(20):
            st = call("GET", cid, tok, fields="status,error_message")
            if st.get("status") == "FINISHED":
                return cid
            if st.get("status") in ("ERROR", "EXPIRED"):
                break
            time.sleep(3)
        raise Rejected(f"черновик не готов: {st}")
    except (OSError, ValueError, KeyError) as e:
        raise Rejected(f"черновик не создан: {type(e).__name__}") from None


def publish(slot, formats):
    posted = base.load("posted.json")
    if slot in posted:
        print(f"{slot}: уже вышел", flush=True)
        return
    fmt, item = base.pick(base.load_items([base.next_format(formats, posted)]), posted)
    try:
        tok = token()
        cid = container(tok, FORMATS[fmt](item))
    except Rejected as e:
        sys.exit(f"Threads отказал ({item['id']}): {e}")
    except (subprocess.CalledProcessError, OSError):
        sys.exit("Не удалось прочитать токен Threads")
    base.mark(slot, item["id"], f"Threads: {slot}, {item['id']}")
    try:
        res = call("POST", "me/threads_publish", tok, creation_id=cid)
    except Rejected as e:
        base.mark(slot, None, f"Threads: {slot} не вышел")
        sys.exit(f"Threads отказал ({item['id']}): {e}")
    except Exception as e:
        sys.exit(f"Непонятно, вышел ли пост ({type(e).__name__}). Повторять не буду, чтобы не было дубля.")
    print(f"{slot}: опубликован {item['id']}, id {res.get('id')}", flush=True)
    try:
        print(call("GET", res["id"], tok, fields="permalink")["permalink"], flush=True)
    except Exception as e:
        print("Ссылку получить не удалось:", e, flush=True)


def code():
    return (DIR / "threads_bot.py").read_bytes() + (DIR.parent / "telegram/bot.py").read_bytes()


def duty():
    """Дежурит RUN_FOR и публикует посты по расписанию. Возвращает False, если были ошибки."""
    now = lambda: base.datetime.now(base.TZ)  # noqa: E731
    base.LATE = LATE
    until = now() + base.RUN_FOR
    started = code()
    not_before = now()
    ok = True
    while now() < until:
        at = None
        try:
            base.sync()
            if code() != started:
                print("Код бота обновился, передаю смену новой версии", flush=True)
                break
            config = base.load("config.json")
            at = base.next_slot(now(), config, base.load("posted.json"))
            if at and now() >= max(at, not_before):
                publish(f"{at:%Y-%m-%d %H:%M}", config[f"{at:%H:%M}"])
                continue
        except SystemExit as e:
            print(e, flush=True)
            ok = False
            not_before = now() + base.RETRY
            continue
        except subprocess.CalledProcessError as e:
            print(f"git не ответил: {e}", flush=True)
            at = None
        pause = base.POLL.total_seconds()
        if at and at > now():
            pause = min(pause, (at - now()).total_seconds())
        time.sleep(max(pause, 0))
    return ok


def relaunch():
    subprocess.run(["gh", "api", "-X", "POST",
                    f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/threads.yml/dispatches",
                    "-f", "ref=main", "-F", "inputs[now]=false"], check=True)


def main():
    if os.environ.get("POST_NOW") == "true":
        slot = f"{datetime.now(base.TZ):%Y-%m-%d %H:%M} вручную {os.environ.get('GITHUB_RUN_ID', '')}".strip()
        chosen = os.environ.get("POST_FORMATS", "").replace(",", " ").split()
        if unknown := set(chosen) - set(FORMATS):
            sys.exit(f"Нет таких форматов: {', '.join(sorted(unknown))}")
        errors = []
        for fmt in chosen or [random.choice(list(FORMATS))]:
            try:
                publish(f"{slot} {fmt}", [fmt])
            except SystemExit as e:
                errors.append(f"{fmt}: {e}")
        if errors:
            sys.exit("\n".join(errors))
        return
    ok = duty()
    relaunch()
    if not ok:
        sys.exit("За смену были ошибки, см. выше")


if __name__ == "__main__":
    main()
