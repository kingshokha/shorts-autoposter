"""Разовая публикация только в YouTube ролика, который уже вышел в других сетях.

Запуск: workflow «YouTube once» с именем ролика без .mp4 (переменная STEM).
Видео после публикации удаляется из queue/, поэтому берётся из истории git,
подпись — из posted/<имя>.txt. Итог пишется в yt_once/<имя>.txt; если там уже
есть строка «id», ролик повторно не загружается.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import publish as p

ROOT = Path(__file__).parent
OUT = ROOT / "yt_once"


def git(*a, **kw):
    return subprocess.run(["git", *a], cwd=ROOT, check=True, capture_output=True, **kw).stdout


def main():
    stem = os.environ["STEM"].strip()
    if p.video_time(Path(stem)) is None or "/" in stem:
        sys.exit(f"Неверное имя ролика: {stem}")
    report = OUT / f"{stem}.txt"
    if report.exists() and report.read_text(encoding="utf-8").startswith("id "):
        sys.exit(f"Уже загружен: {report.read_text(encoding='utf-8')}")
    caption = (ROOT / "posted" / f"{stem}.txt").read_text(encoding="utf-8").strip()
    video = f"queue/{stem}.mp4"
    added = git("log", "-1", "--diff-filter=AM", "--format=%H", "--", video, text=True).strip()
    if not added:
        sys.exit(f"В истории нет {video}")

    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        mp4 = Path(tmp) / f"{stem}.mp4"
        mp4.write_bytes(git("show", f"{added}:{video}"))
        try:
            vid = p.publish_youtube(mp4, caption)
            text = f"id {vid}\npublic\nhttps://youtube.com/shorts/{vid}\n"
        except Exception as e:
            ok, text = False, f"ошибка: {e}\n"
    print(text, flush=True)
    OUT.mkdir(exist_ok=True)
    report.write_text(text, encoding="utf-8")
    git("add", "yt_once")
    git("commit", "-qm", f"YouTube: разовая публикация {stem}")
    git("pull", "--rebase", "-q")
    git("push", "-q")
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
