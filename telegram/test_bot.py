"""python3 telegram/test_bot.py — без сети: Telegram и git-сервер поддельные."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import bot


def at(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=bot.TZ)


class Pure(unittest.TestCase):
    def test_items(self):
        for time, formats in bot.load("config.json").items():
            datetime.strptime(time, "%H:%M")
            self.assertTrue(formats)
            self.assertLessEqual(set(formats), set(bot.FORMATS))
        items = bot.load_items(bot.FORMATS)
        self.assertEqual(len({i["id"] for _, i in items}), len(items))
        for fmt, item in items:
            method, p = bot.FORMATS[fmt](item)
            self.assertNotRegex(json.dumps(p, ensure_ascii=False), "[а-яА-ЯёЁ]")
            if method == "sendMessage":
                self.assertLess(len(p["text"]), 4096)
                continue
            self.assertEqual(p["options"][p["correct_option_ids"][0]]["text"], item["answer"])

    def test_slots(self):
        times = ["12:00", "23:30"]
        slot = lambda now, posted={}: bot.next_slot(at(now), times, posted)
        self.assertEqual(slot("2026-12-29 11:11"), at("2026-12-29 12:00"))
        self.assertEqual(slot("2026-12-29 13:59"), at("2026-12-29 12:00"))
        self.assertEqual(slot("2026-12-29 14:01"), at("2026-12-29 23:30"))
        self.assertEqual(slot("2026-12-29 12:11", {"2026-12-29 12:00": "x"}), at("2026-12-29 23:30"))
        self.assertEqual(slot("2026-12-29 23:59", {"2026-12-29 23:30": "x"}), at("2026-12-30 12:00"))
        self.assertEqual(slot("2026-12-30 00:41"), at("2026-12-29 23:30"))

    def test_formats_take_turns(self):
        formats, posted, got = ["gap", "idiom", "reply"], {"2026-12-28 20:00": "idiom-001"}, []
        for day in range(1, 7):
            got.append(bot.next_format(formats, posted))
            posted[f"2027-01-0{day} 12:00"] = "word-001"
            posted[f"2027-01-0{day} 20:00"] = f"{got[-1]}-002"
        self.assertEqual(got, ["gap", "reply", "idiom"] * 2)

    def test_pick(self):
        items = [("gap", {"id": x}) for x in "abc"]
        self.assertEqual(bot.pick(items, {"1": "a", "2": "c"})[1]["id"], "b")
        self.assertEqual(bot.pick(items, {"1": "b", "2": "a", "3": "c"})[1]["id"], "b")

    def test_channel(self):
        for raw in ("@eng", "eng", "https://t.me/eng", " t.me/eng/ "):
            self.assertEqual(bot.channel(raw), "@eng")
        self.assertEqual(bot.channel("-100123"), -100123)


class Publish(unittest.TestCase):
    def setUp(self):
        self.mode, self.sent = "ok", []
        test = self

        class Tg(BaseHTTPRequestHandler):
            def do_POST(self):
                test.sent.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                code, body = {"ok": (200, {"ok": True, "result": {"message_id": 7}}),
                              "reject": (403, {"ok": False, "description": "Forbidden"}),
                              "garbage": (502, None)}[test.mode]
                self.send_response(code)
                self.end_headers()
                self.wfile.write(json.dumps(body).encode() if body else b"oops")

            def log_message(self, *a):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Tg)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.tmp = Path(tempfile.mkdtemp())
        sh = lambda *a, cwd=self.tmp: subprocess.run(a, cwd=cwd, check=True, capture_output=True)
        sh("git", "init", "-q", "--bare", "-b", "main", "origin")
        for name in ("work", "other"):
            sh("git", "clone", "-q", "origin", name)
            for k, v in (("user.name", "t"), ("user.email", "t@t"), ("commit.gpgsign", "false")):
                sh("git", "config", k, v, cwd=self.tmp / name)
        self.work = self.tmp / "work"
        shutil.copytree(bot.DIR, self.work / "telegram", ignore=shutil.ignore_patterns("__pycache__"))
        (self.work / "telegram/posted.json").write_text("{}")
        sh("git", "checkout", "-qB", "main", cwd=self.work)
        sh("git", "add", ".", cwd=self.work)
        sh("git", "commit", "-qm", "init", cwd=self.work)
        sh("git", "push", "-qu", "origin", "main", cwd=self.work)
        # Параллельный коммит другого workflow: наш push должен его пережить.
        sh("git", "pull", "-q", "origin", "main", cwd=self.tmp / "other")
        (self.tmp / "other/x").write_text("x")
        sh("git", "add", ".", cwd=self.tmp / "other")
        sh("git", "commit", "-qm", "other", cwd=self.tmp / "other")
        sh("git", "push", "-q", "origin", "HEAD:main", cwd=self.tmp / "other")

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        shutil.rmtree(self.tmp)

    def run_bot(self, code=None, **env):
        base = {**os.environ, "TELEGRAM_API_BASE": f"http://127.0.0.1:{self.server.server_port}", "no_proxy": "127.0.0.1",
                "TG_BOT_TOKEN": "1:x", "TG_CHANNEL": "@eng", "POST_NOW": "true", "GITHUB_RUN_ID": "5"}
        return subprocess.run([sys.executable, *(["-c", code] if code else ["bot.py"])], cwd=self.work / "telegram", env={**base, **env}, capture_output=True, text=True)

    def remote_posted(self):
        out = subprocess.run(["git", "show", "main:telegram/posted.json"], cwd=self.tmp / "origin", check=True, capture_output=True, text=True)
        return json.loads(out.stdout)

    def test_ok(self):
        r = self.run_bot()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.sent[0]["chat_id"], "@eng")
        self.assertEqual(len(self.remote_posted()), 1)

    def test_reject_can_retry(self):
        self.mode = "reject"
        r = self.run_bot()
        self.assertEqual(r.returncode, 1)
        self.assertIn("Forbidden", r.stderr)
        self.assertEqual(self.remote_posted(), {})

    def test_unclear_not_repeated(self):
        self.mode = "garbage"
        self.assertEqual(self.run_bot().returncode, 1)
        self.assertEqual(len(self.remote_posted()), 1)

    def test_chosen_formats(self):
        r = self.run_bot(POST_FORMATS="word, idiom")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Word of the day", self.sent[0]["text"])
        self.assertIn("Idiom", self.sent[1]["question"])
        self.assertEqual(len(self.remote_posted()), 2)
        self.assertEqual(self.run_bot(POST_FORMATS="nope").returncode, 1)

    def duty(self, delay, run_for=6, before=""):
        """Короткое дежурство; пост назначен через delay секунд от сейчас (часы бота сдвинуты)."""
        (self.work / "telegram/config.json").write_text('{"12:00": ["gap"]}')
        for a in (["pull", "-q", "--rebase", "--autostash"], ["commit", "-qam", "config"], ["push", "-q"]):
            subprocess.run(["git", *a], cwd=self.work, check=True, capture_output=True)
        code = f"""
import bot, datetime as d
shift = d.datetime(2027, 1, 5, 12, tzinfo=bot.TZ) - d.timedelta(seconds={delay}) - d.datetime.now(bot.TZ)
class Clock(d.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls.fromtimestamp((d.datetime.now(tz) + shift).timestamp(), tz)
bot.datetime = Clock
bot.RUN_FOR, bot.POLL, bot.RETRY = (d.timedelta(seconds=x) for x in ({run_for}, 1, 2))
bot.relaunch = lambda: print("RELAUNCH")
{before}
bot.main()
"""
        return self.run_bot(code, POST_NOW="false")

    def test_duty_posts_once_on_time(self):
        r = self.duty(3)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(list(self.remote_posted()), ["2027-01-05 12:00"])
        self.assertIn("RELAUNCH", r.stdout)

    def test_duty_retries_after_reject(self):
        self.mode = "reject"
        threading.Timer(3, lambda: setattr(self, "mode", "ok")).start()
        r = self.duty(0, run_for=9)
        self.assertEqual(r.returncode, 1)
        self.assertGreaterEqual(len(self.sent), 2)
        self.assertLessEqual(len(self.sent), 5)
        self.assertEqual(list(self.remote_posted()), ["2027-01-05 12:00"])
        self.assertIn("RELAUNCH", r.stdout)

    def test_duty_ignores_old_slot(self):
        self.assertEqual(self.duty(-3 * 3600, run_for=2).returncode, 0)
        self.assertEqual(self.sent, [])

    def test_no_secrets(self):
        self.assertEqual(self.run_bot(TG_BOT_TOKEN="").returncode, 0)
        self.assertEqual(self.sent, [])


if __name__ == "__main__":
    unittest.main()
