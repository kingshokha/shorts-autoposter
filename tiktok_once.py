"""Разовая публикация только в TikTok роликов, уже вышедших в других сетях.

Запуск: workflow «TikTok once», имена роликов без .mp4 через пробел (переменная STEMS).
Видео берётся из истории git, подпись — из posted/<имя>.txt. Итог пишется в
tiktok_once/<имя>.txt; ролик с любым итогом повторно не загружается, чтобы не
вышел дубль: для новой попытки файл с ошибкой надо удалить. На первой ошибке
остальные ролики не публикуются.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import requests

import publish as p

ROOT = Path(__file__).parent
OUT = ROOT / "tiktok_once"


def git(*a, **kw):
    return subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True, **kw).stdout


def post(stem):
    """Опубликовать один ролик. Возвращает True, если Buffer подтвердил выход."""
    if p.video_time(Path(stem)) is None or "/" in stem:
        sys.exit(f"Неверное имя ролика: {stem}")
    report = OUT / f"{stem}.txt"
    if report.exists():
        print("Пропускаю, уже есть итог:", stem, report.read_text(encoding="utf-8"), flush=True)
        return True
    caption = (ROOT / "posted" / f"{stem}.txt").read_text(encoding="utf-8").strip()
    video = f"queue/{stem}.mp4"
    added = git("log", "-1", "--diff-filter=AM", "--format=%H", "--", video, text=True).strip()
    if not added:
        sys.exit(f"В истории нет {video}")

    ok = False
    with tempfile.TemporaryDirectory() as tmp:
        mp4 = Path(tmp) / f"{stem}.mp4"
        mp4.write_bytes(git("show", f"{added}:{video}"))
        try:
            pid, ok = p.publish_tiktok(mp4, caption)
            text = f"id {pid}\n{'опубликован' if ok else 'отправлен, выход не подтверждён'}\n"
            if ok:
                try:
                    link = p.buffer_api("query($id: PostId!) { post(input: {id: $id}) { externalLink } }",
                                        {"id": pid})["post"]["externalLink"]
                    text += f"{link or ''}\n"
                except (RuntimeError, requests.RequestException, ValueError) as e:
                    print("Ссылку получить не удалось:", e, flush=True)
        except Exception as e:
            text = f"ошибка: {e}\n"
    print(stem, text, flush=True)
    OUT.mkdir(exist_ok=True)
    report.write_text(text, encoding="utf-8")
    git("add", "tiktok_once")
    git("commit", "-qm", f"TikTok: разовая публикация {stem}")
    git("pull", "--rebase", "-q")
    git("push", "-q")
    return ok


def main():
    for stem in os.environ["STEMS"].split():
        if not post(stem):
            sys.exit(1)


if __name__ == "__main__":
    main()
