import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

from test_title import FakeBackend, agy_title_pro as app
from themes import examples, render

CID = "11111111-2222-4333-8444-555555555555"
TOPIC = "🧩 登录模块｜验证码修复"


def answer(state, action="rename"):
    return {"task_state": state, "action": action, "title": TOPIC, "reason": "测试"}, {}


class ProgressTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        app.atomic_json(self.root / "config.json", {"language":"zh-CN"})
        self.backend = FakeBackend({"name": "旧标题", "turns": [
            {"id": "0", "messages": [{"role": "user", "text": "修复验证码"}]}]})
        self.model = Mock(return_value=answer("active"))

    def process(self, apply=True):
        return app.process_conversation(self.backend, self.model, CID, self.root,
                                        app.load_config(self.root), apply=apply)

    def theme(self, theme):
        app.atomic_json(self.root / "config.json", {"theme": theme, "language": "zh-CN"})

    def test_lifecycle_preserves_topic_and_reopens(self):
        self.assertEqual(self.process()["title"], "● 登录模块 · 验证码修复")
        for index, (state, symbol) in enumerate(zip(
                ["waiting", "blocked", "done", "active"], "◐!✓●"), 1):
            self.backend.conv["turns"].append({"id": str(index), "messages": [
                {"role": "user", "text": "继续"}, {"role": "assistant", "text": state}],
                "raw_user_text": "继续"})
            self.model.return_value = answer(state, "keep")
            self.assertEqual(self.process()["title"], f"{symbol} 登录模块 · 验证码修复")
            self.assertEqual(self.model.call_args.args[0]["current_title"], TOPIC)

    def test_themes_are_local_and_preview_is_read_only(self):
        self.process()
        for key, title in [("minimal", "◇ 登录模块 · 验证码修复"),
                           ("compact", "● 登录模块｜验证码修复"),
                           ("plain", "登录模块 · 验证码修复")]:
            self.theme(key)
            before = self.backend.conv["name"]
            self.assertEqual(self.process(False)["title"], title)
            self.assertEqual(self.backend.conv["name"], before)
            self.assertEqual(self.process()["title"], title)
        self.assertEqual(self.model.call_count, 1)

    def test_status_persists_in_plain_theme(self):
        self.theme("plain")
        self.process()
        self.backend.conv["turns"][0]["messages"].append({"role": "assistant", "text": "修复完成"})
        self.model.return_value = answer("done", "keep")
        self.assertEqual(self.process()["status"], "kept")
        self.theme("focus")
        self.assertEqual(self.process()["title"], "✓ 登录模块 · 验证码修复")
        self.assertEqual(self.model.call_count, 2)

    def test_no_topic_keep_does_not_format_unmanaged_title(self):
        self.model.return_value = answer("idle", "keep")
        self.assertEqual(self.process()["title"], "旧标题")
        self.assertFalse(self.backend.renamed_to)

    def test_bad_state_fails_closed(self):
        for value in (None, "success", [], "●"):
            self.model.return_value = answer(value)
            with self.assertRaises(ValueError):
                self.process()
        self.assertFalse(self.backend.renamed_to)

    def test_theme_change_during_inference(self):
        def change(ctx):
            self.theme("plain")
            return answer("active")
        self.model.side_effect = change
        self.assertEqual(self.process()["status"], "stale_result")
        self.assertFalse(self.backend.renamed_to)

    def test_conflicting_display_name(self):
        self.backend.titles.add("● 登录模块 · 验证码修复")
        self.assertEqual(self.process()["status"], "ambiguous_title")
        self.assertEqual(self.model.call_count, 2)
        self.assertFalse(self.backend.renamed_to)

    def test_long_reply_retains_final_blocker(self):
        msg = {"role": "assistant", "text": "内容" * 1000 + "构建失败"}
        self.assertTrue(app.excerpt(msg, 300).endswith("构建失败"))

    def test_language_change_invalidates_cache(self):
        self.process()
        app.atomic_json(self.root / "config.json", {"language": "en"})
        self.model.return_value = {"action": "rename", "title": "🧩 Login｜Fix expiry",
                                   "reason": "translate", "task_state": "active"}, {}
        self.assertEqual(self.process()["title"], "● Login · Fix expiry")
        self.assertEqual(self.model.call_args.args[0]["target_language"], "en")
        self.assertEqual(self.model.call_count, 2)

    def test_english_goal_rejected_for_chinese(self):
        self.model.return_value = {"action": "rename", "title": "🧩 Login｜Fix expiry",
                                   "reason": "test", "task_state": "waiting"}, {}
        self.assertEqual(self.process()["status"], "language_mismatch")
        self.assertFalse(self.backend.renamed_to)

    def test_language_modes(self):
        from title_language import resolve
        for code in ["auto", "zh-Hant", "zh-Hans-CN", "en-US", "ja"]:
            self.assertEqual(resolve(code), code)
        with self.assertRaises(ValueError):
            resolve("not a language")

    def test_cli(self):
        entry = Path(__file__).resolve().parents[1] / "skills/agy-title-pro/scripts/run.py"
        def cli(*args):
            return subprocess.run([sys.executable, str(entry), *args],
                                  env={**os.environ, "AGY_TITLE_PRO_DATA": str(self.root)},
                                  capture_output=True, encoding="utf8")
        self.assertEqual(json.loads(cli("themes").stdout), examples())
        self.assertEqual(json.loads(cli("configure", "--theme", "minimal").stdout)["theme"], "minimal")
        self.assertNotEqual(cli("configure", "--theme", "bad").returncode, 0)
        self.assertEqual(app.load_config(self.root)["theme"], "minimal")

    def test_all_markers_and_length(self):
        for category in app.EMOJI:
            topic = category + " " + "A" * 40 + "｜XY"
            for theme in app.THEMES:
                for state in app.STATES:
                    title = render(topic, state, theme)
                    self.assertLessEqual(len(title), 48)
                    self.assertNotIn(category, title)
