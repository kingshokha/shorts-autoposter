"""Разовая публикация только в Facebook: видео из fb_queue/.

Подпись берётся из posted/<имя>.txt (или fb_queue/<имя>.txt). После успешной
публикации видео удаляется, итог пишется в fb_queue/result.txt.
"""
import subprocess
from datetime import datetime
from pathlib import Path

import publish as p

ROOT = Path(__file__).parent
Q = ROOT / "fb_queue"


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT)


def already_on_page(caption):
    """Есть ли на странице рилс с такой же подписью (чтобы не выложить дважды)."""
    page_id, _, token, _ = p.fb_target()
    head = caption[:60]
    for path in (f"{page_id}/video_reels", f"{page_id}/videos"):
        try:
            data = p.fb_api("GET", path, params={
                "fields": "id,description,created_time", "limit": 25, "access_token": token}).get("data", [])
        except RuntimeError as e:
            print("Не удалось проверить", path, str(e)[:150], flush=True)
            continue
        for v in data:
            if head and (v.get("description") or "").startswith(head):
                return v["id"]
    return None


def main():
    lines = [f"{datetime.now(p.TZ):%Y-%m-%d %H:%M}", "Facebook: " + p.fb_check()]
    for mp4 in sorted(Q.glob("*.mp4")):
        txt = next((t for t in (Q / f"{mp4.stem}.txt", p.POSTED / f"{mp4.stem}.txt") if t.exists()), None)
        caption = txt.read_text(encoding="utf-8").strip() if txt else ""
        found = already_on_page(caption)
        if found:
            lines.append(f"{mp4.name}: уже есть на странице, video id {found}")
            mp4.unlink()
            continue
        try:
            vid = p.publish_facebook(mp4, caption)
            lines.append(f"{mp4.name}: опубликовано, video id {vid}")
            mp4.unlink()
        except Exception as e:  # видео остаётся в очереди для повтора
            lines.append(f"{mp4.name}: ошибка {e}")
    print("\n".join(lines), flush=True)
    (Q / "result.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    git("add", "-A", "fb_queue")
    git("commit", "-qm", "Facebook: разовая публикация")
    git("pull", "--rebase", "--autostash", "-q")
    git("push", "-q")


if __name__ == "__main__":
    main()
