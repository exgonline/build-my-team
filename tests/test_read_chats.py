"""Run with: python3 -m unittest discover -s tests"""
import contextlib
import io
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "build-my-team" / "scripts"))

import read_chats  # noqa: E402

# Made-up values, joined here so that no secret scanner mistakes them for real ones
FAKE_KEY = "sk-" + "ab12" * 8


def said(text, cwd="/work/bakery", **more):
    return {"type": "user", "cwd": cwd, "message": {"role": "user", "content": text}, **more}


class Mask(unittest.TestCase):
    def test_private_values_are_hidden(self):
        cases = {
            "my password is hunter2 ok": "hunter2",
            'password: "two words"': "two words",
            "token=abc123": "abc123",
            f"use {FAKE_KEY} please": FAKE_KEY,
            "mail jo@example.com today": "jo@example.com",
            "call +44 7700 900123": "900123",
            "call 07700900123.": "900123",
            "card 4242 4242 4242 4242": "4242",
            "postgres://admin:pw@db.example/x": "pw@",
            "see https://example.com/reset?code=9": "code=9",
            "open /home/jo/notes.txt": "jo",
            "-----BEGIN PRIVATE KEY-----\nabc\ndef": "abc",
            "x " * 195 + FAKE_KEY: "ab12",
            "password is: hunter2": "hunter2",
            "the password for the router is hunter2": "hunter2",
            "password:\nhunter2": "hunter2",
            "DB_PASSWORD=hunter2": "hunter2",
            '{"password": "hunter2"}': "hunter2",
            "passwords: hunter2": "hunter2",
            "pwd=hunter2": "hunter2",
            "my pin is 4711": "4711",
            "pin code 1234": "1234",
            "DB_PASS=hunter2": "hunter2",
            "pw: hunter2": "hunter2",
            "user bob pass hunter2": "hunter2",
            "STRIPE_KEY=abcdefgh": "abcdefgh",
            "sshpass -p hunter2": "hunter2",
            "the password for the router:\nhunter2": "hunter2",
            "passwords:\n- first\n\n- hunter2": "hunter2",
            "curl -u bob:hunter2": "hunter2",
            "CLIENT_SECRET=abc123": "abc123",
            "secret_key: abcd1234": "abcd1234",
            "Authorization: Basic Zm9v": "Zm9v",
            "postgres://u:p/w@host/db": "p/w",
            "it says eyJhbGci.eyJz.abc": "eyJ",
            "password = correct horse battery": "horse",
            "server 10.0.0.5": "10.0",
            "sort code 12-34-56": "34",
            "number AB123456C": "123456",
            "born 12/03/1980": "1980",
            "www.bank.com/reset?t=abc": "t=abc",
            "bank.com/reset?t=abc": "t=abc",
            "look in /home/alice": "alice",
            "/mnt/c/Users/Alice/x": "Alice",
            "C:\\Users\\Alice\\x": "Alice",
            "+44 (0)161 496 0000": "161",
            "(0161) 496-0000": "0161",
        }
        for text, private in cases.items():
            with self.subTest(text[:40]):
                self.assertNotIn(private, read_chats.clean(text))

    def test_pasted_and_added_blocks_are_left_out(self):
        for block in ('<pasted_content id="3f">secret</pasted_content id="3f">', "<system-reminder>secret</system-reminder>",
                      "<app-event>secret</app-event>", '<pasted_content id="3f">secret, never closed'):
            with self.subTest(block):
                self.assertEqual(read_chats.clean(f"before {block}").split(), ["before"])

    def test_a_very_long_message_is_quick(self):
        start = time.monotonic()
        for text in ("a" * 200_000, "a." * 100_000, "a@" * 100_000, "1 " * 100_000, "\u6f22" * 200_000, "\u6f22_" * 100_000, "word " * 40_000):
            read_chats.clean(text)
        # A bad pattern takes minutes here, a good one a second or two. The room is for slow computers.
        self.assertLess(time.monotonic() - start, 20)

    def test_ordinary_text_stays(self):
        for text in ("Plan the spring menu for 2027", "Yes, merge it", "Compare 3 quotes of 1,200 each", "The secretary needs the minutes by Friday",
                     "All tests pass now", "\u6f22\u5b57" * 110):
            self.assertEqual(read_chats.clean(text), text)


class Typed(unittest.TestCase):
    def test_only_what_a_person_typed(self):
        result = [{"type": "tool_result", "content": "x"}]
        others = [
            said("x", isMeta=True), said("x", isSidechain=True), said("x", isCompactSummary=True), said(result),
            said("x", entrypoint="sdk-cli"), said("x", origin={"kind": "peer"}), said("<task-notification>x"), {"type": "assistant", "message": {"content": "x"}},
            said("x", turnOrigin="sdk"), said("x", turnOrigin="host_synthetic"), said(None), said([1, None]), {"type": "user", "message": "x"}, {"type": "user"}, [], None, 3,
        ]
        for record in others:
            with self.subTest(str(record)[:60]):
                self.assertEqual(read_chats.typed_text(record), "")
        self.assertEqual(read_chats.typed_text(said([{"type": "text", "text": "hello"}, {"type": "image"}])), "hello")
        self.assertEqual(read_chats.typed_text(said("hello", origin={"kind": "human"})), "hello")


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def chat(self, name, *records):
        path = self.root / "some-project" / f"{name}.jsonl"
        path.parent.mkdir(exist_ok=True)
        path.write_text("not json\n" + "\n".join(json.dumps(r) for r in records) + '\n{"type": "user", "mess', encoding="utf-8")

    def run_it(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = read_chats.main([*args, "--chats", str(self.root)])
        return code, out.getvalue()

    def test_one_project_does_not_show_another(self):
        self.chat("a", said("plan the menu"), said("inside", cwd="/work/bakery/web"), said("private", cwd="/work/bakery-two"))
        _, text = self.run_it("--project", "/work/bakery")
        self.assertIn("plan the menu", text)
        self.assertIn("inside", text)
        self.assertNotIn("private", text)

    def test_count_only_shows_no_message(self):
        self.chat("a", said("plan the menu"), said("Plan the menu"))
        code, text = self.run_it("--all-projects", "--count-only")
        self.assertEqual(code, 0)
        self.assertIn("1 different messages in 1 chats", text)
        self.assertNotIn("menu", text)

    def test_a_long_chat_does_not_hide_a_short_one(self):
        self.chat("long", *(said(f"long {'abcdefghij'[n]}") for n in range(10)))
        self.chat("short", said("short one"))
        _, text = self.run_it("--all-projects", "--limit", "4")
        self.assertIn("short one", text)
        self.assertIn("Showing 4.", text)

    def test_an_old_message_in_a_chat_that_is_still_used_is_left_out(self):
        self.chat("a", said("long ago", timestamp="2020-01-01T10:00:00.000Z"), said("lately", timestamp="2999-01-01T10:00:00.000Z"))
        _, text = self.run_it("--all-projects")
        self.assertIn("lately", text)
        self.assertNotIn("long ago", text)

    def test_no_chats(self):
        self.assertEqual(self.run_it("--all-projects")[0], 0)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(read_chats.main(["--all-projects", "--chats", str(self.root / "none")]), 1)


if __name__ == "__main__":
    unittest.main()
