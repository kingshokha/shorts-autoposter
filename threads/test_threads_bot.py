"""python3 threads/test_threads_bot.py — без сети: Threads поддельный, git отключён."""
import json
import re
import unittest
from datetime import datetime
from unittest import mock

import threads_bot as bot


class Texts(unittest.TestCase):
    def test_items(self):
        for t, formats in bot.base.load("config.json").items():
            datetime.strptime(t, "%H:%M")
            self.assertTrue(formats)
            self.assertLessEqual(set(formats), set(bot.FORMATS))
        items = bot.base.load_items(bot.FORMATS)
        self.assertEqual(len({i["id"] for _, i in items}), len(items))
        for fmt, item in items:
            with self.subTest(item["id"]):
                p = bot.FORMATS[fmt](item)
                self.assertNotRegex(p["text"], "[а-яА-ЯёЁ]")
                if "text_entities" in p:
                    e = json.loads(p["text_entities"])[0]
                    raw = p["text"].encode("utf-16-le")
                    self.assertTrue(raw[:e["offset"] * 2].decode("utf-16-le").endswith("answer: "))
                    self.assertEqual(len(raw), (e["offset"] + e["length"]) * 2)
                if "wrong" in item:
                    opts = json.loads(p["poll_attachment"])
                    self.assertEqual(len(opts), 4)
                    hidden = p["text"].split("Tap to see the answer: ")[1]
                    if "A" in opts.values():
                        letter = hidden[0]
                        self.assertEqual(re.search(rf"^{letter}\) (.+)$", p["text"], re.M)[1], item["answer"])
                    else:
                        self.assertTrue(hidden.startswith(item["answer"]))


class Publish(unittest.TestCase):
    def run_publish(self, on_publish):
        self.posted, calls = {}, []

        def call(method, path, tok, **p):
            calls.append(path)
            if path == "me/threads_publish":
                return on_publish()
            return {"id": "c1", "status": "FINISHED"}

        def mark(slot, item, msg):
            if item is None:
                self.posted.pop(slot)
            else:
                self.posted[slot] = item
        with mock.patch.object(bot, "call", call), mock.patch.object(bot, "token", lambda: "t"), \
                mock.patch.object(bot.base, "mark", mark):
            bot.publish("2027-01-01 12:05", ["poll"])

    def test_ok(self):
        self.run_publish(lambda: {"id": "9"})
        self.assertEqual(len(self.posted), 1)

    def test_rejected_can_retry(self):
        def no():
            raise bot.Rejected("x")
        with self.assertRaises(SystemExit):
            self.run_publish(no)
        self.assertEqual(self.posted, {})

    def test_unclear_not_repeated(self):
        def no():
            raise TimeoutError
        with self.assertRaises(SystemExit):
            self.run_publish(no)
        self.assertEqual(len(self.posted), 1)


if __name__ == "__main__":
    unittest.main()
