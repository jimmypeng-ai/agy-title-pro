"""agy-title-pro 核心逻辑单元测试（不调用真实模型，不碰真实用户数据）。"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import agy_adapter
import agy_title_pro


class FakeBackend:
    def __init__(self, conv: dict, titles: set[str] | None = None):
        self.conv = json.loads(json.dumps(conv))
        self.titles = set(titles or set())
        self.renamed_to = []

    def read(self, conversation_id: str, **kwargs) -> dict:
        return json.loads(json.dumps(self.conv))

    def list_titles(self, project_id: str = "", *, exclude_id: str = "") -> set[str]:
        return set(self.titles)

    def rename(self, conversation_id: str, title: str, *, allow_pbtxt_fallback: bool = True, expected_title=None) -> str:
        self.conv["name"] = title
        self.renamed_to.append(title)
        return "conversation_service"


class AgyTitleProTests(unittest.TestCase):
    def test_pbtxt_parse_and_replace_preserves_other_fields(self):
        orig = 'title:"Old \\"Title\\"" last_user_view_time:{seconds:123 nanos:456} pinned:true'
        parsed = agy_adapter.parse_pbtxt_annotation(orig)
        self.assertEqual(parsed["title"], 'Old "Title"')
        self.assertTrue(parsed["pinned"])
        self.assertFalse(parsed["archived"])

        updated = agy_adapter.replace_pbtxt_title(orig, "🧩 agy-title-pro｜自动命名")
        self.assertIn('title:"🧩 agy-title-pro｜自动命名"', updated)
        self.assertIn("last_user_view_time:{seconds:123 nanos:456}", updated)
        self.assertIn("pinned:true", updated)

    def test_transcript_parser_extracts_user_request_and_final_reply(self):
        with tempfile.TemporaryDirectory() as tmp:
            tpath = Path(tmp) / "transcript.jsonl"
            lines = [
                {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "status": "DONE",
                 "content": "<USER_REQUEST>\n帮我做个自动命名插件\n</USER_REQUEST>\n<ADDITIONAL_METADATA>x</ADDITIONAL_METADATA>"},
                {"step_index": 1, "source": "MODEL", "type": "PLANNER_RESPONSE", "status": "DONE",
                 "thinking": "internal", "tool_calls": [{"name": "read_file"}]},
                {"step_index": 2, "source": "MODEL", "type": "GENERIC", "status": "DONE", "content": "tool output"},
                {"step_index": 3, "source": "MODEL", "type": "PLANNER_RESPONSE", "status": "DONE",
                 "content": "好的，插件方案如下。"},
            ]
            tpath.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines), encoding="utf-8")
            turns = agy_adapter.read_transcript_turns(tpath)
            self.assertEqual(len(turns), 1)
            self.assertEqual(turns[0]["messages"][0], {"role": "user", "text": "帮我做个自动命名插件"})
            self.assertEqual(turns[0]["messages"][1], {"role": "assistant", "text": "好的，插件方案如下。"})

    def test_validate_candidate_rules(self):
        ok = agy_title_pro.validate_candidate(
            {"action": "rename", "title": "🧩 agy-title-pro｜自动命名", "reason": "明确目标"}, ""
        )
        self.assertEqual(ok["title"], "🧩 agy-title-pro｜自动命名")

        for bad in (
            "🧩 缺少分隔符",
            "🧩 用半角|分隔",
            "🔥 不允许的图标｜测试",
            "🧩 对象｜目标 🚀",
            "🧩 路径｜/Users/test",
            "🧩 边缘空格 ｜目标",
        ):
            with self.assertRaises(ValueError, msg=bad):
                agy_title_pro.validate_candidate({"action": "rename", "title": bad, "reason": "bad"}, "")

    def test_manual_title_protection_and_confirmation_skip(self):
        cid = "11111111-2222-4333-8444-555555555555"
        conv = {
            "id": cid,
            "name": "Initial Auto Title",
            "archived": False,
            "is_subagent": False,
            "project_id": "proj-1",
            "cwd": "/Users/example/Desktop",
            "read_backend": "conversation_service",
            "turns": [
                {"id": "0", "raw_user_text": "实现一个 Antigravity 自动命名插件", "has_attachments": False,
                 "messages": [{"role": "user", "text": "实现一个 Antigravity 自动命名插件"}]},
            ],
        }
        backend = FakeBackend(conv)
        calls = []

        def fake_gen(ctx):
            calls.append(ctx)
            return {"task_state": "active", "action": "rename", "title": "🧩 agy-title-pro｜自动命名插件", "reason": "明确开发目标"}, {"total_tokens": 100}

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = agy_title_pro.load_config(root)

            # 第 1 轮：重命名并建立基线
            r1 = agy_title_pro.process_conversation(backend, fake_gen, cid, root, cfg, apply=True)
            self.assertEqual(r1["status"], "renamed")
            self.assertEqual(len(calls), 1)

            # 第 2 轮：纯确认「好的」应零模型调用直接跳过
            backend.conv["turns"].append(
                {"id": "4", "raw_user_text": "好的！", "has_attachments": False,
                 "messages": [{"role": "user", "text": "好的！"}]}
            )
            r2 = agy_title_pro.process_conversation(backend, fake_gen, cid, root, cfg, apply=True)
            self.assertEqual(r2["status"], "kept")
            self.assertEqual(r2.get("skip_reason"), "confirmation_only")
            self.assertEqual(len(calls), 1)

            # 用户手工改名后：应自动锁定并不调用模型
            backend.conv["name"] = "我手工起的标题"
            backend.conv["turns"].append(
                {"id": "8", "raw_user_text": "再加个用量统计", "has_attachments": False,
                 "messages": [{"role": "user", "text": "再加个用量统计"}]}
            )
            r3 = agy_title_pro.process_conversation(backend, fake_gen, cid, root, cfg, apply=True)
            self.assertEqual(r3["status"], "manual_title")
            self.assertEqual(len(calls), 1)
            r4 = agy_title_pro.process_conversation(backend, fake_gen, cid, root, cfg, apply=True)
            self.assertEqual(r4["status"], "locked")

    def test_desktop_hook_filter_blocks_cli(self):
        self.assertTrue(agy_title_pro.is_desktop_hook_event({
            "transcriptPath": "/Users/a/.gemini/antigravity/brain/123/.system_generated/logs/transcript.jsonl"
        }))
        self.assertTrue(agy_title_pro.is_desktop_hook_event({
            "transcriptPath": r"C:\Users\a\.gemini\antigravity\brain\123\.system_generated\logs\transcript.jsonl"
        }))
        self.assertFalse(agy_title_pro.is_desktop_hook_event({
            "transcriptPath": "/Users/a/.gemini/antigravity-cli/brain/123/.system_generated/logs/transcript.jsonl"
        }))

    def test_db_meta_decodes_windows_and_posix_workspace_uris(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp)
            db_path = app_dir / "conversation_summaries.db"
            cid = "33333333-4444-4555-8666-777777777777"
            conn = sqlite3.connect(str(db_path))
            conn.execute(
                "CREATE TABLE conversation_summaries "
                "(conversation_id TEXT, title TEXT, workspace_uris TEXT, project_id TEXT, parent_conversation_id TEXT, nesting_depth INTEGER)"
            )
            conn.execute(
                "INSERT INTO conversation_summaries VALUES (?, ?, ?, ?, ?, ?)",
                (
                    cid,
                    "Test",
                    json.dumps([
                        "file:///f%3A/Antigravity%20CLI/antigravity/%E9%A1%B9%E7%9B%AE%E6%B5%8B%E8%AF%95",
                        "file:///Users/demo/my-project",
                    ]),
                    "proj-win",
                    "",
                    0,
                ),
            )
            conn.commit()
            conn.close()
            meta = agy_adapter.AntigravityBackend(data_root=app_dir)._read_db_meta(cid)
            self.assertEqual(meta["workspaces"], [
                "f:/Antigravity CLI/antigravity/项目测试",
                "/Users/demo/my-project",
            ])
            self.assertEqual(agy_title_pro.project_hint({"cwd": meta["workspaces"][0]}), "项目测试")

    def test_hooks_json_uses_cross_platform_fallback_command(self):
        hooks_path = Path(__file__).resolve().parents[1] / "hooks.json"
        data = json.loads(hooks_path.read_text(encoding="utf-8"))
        cmd = data["agy-title-pro"]["Stop"][0]["command"]
        self.assertIn("./scripts/agy_title_pro.py hook", cmd)
        self.assertNotIn("for p in", cmd)
        self.assertIn("python ./scripts/agy_title_pro.py hook", cmd)

    def test_same_turn_new_reply_reassesses_progress(self):
        cid = "22222222-3333-4444-8555-666666666666"
        conv = {
            "id": cid,
            "name": "Initial",
            "archived": False,
            "is_subagent": False,
            "project_id": "proj-1",
            "cwd": "/Users/example/Desktop",
            "read_backend": "pbtxt_fallback",
            "turns": [
                {"id": "0", "raw_user_text": "执行每日数据归因采集与同步任务", "has_attachments": False,
                 "messages": [
                     {"role": "user", "text": "执行每日数据归因采集与同步任务"},
                     {"role": "assistant", "text": "进度 1"},
                 ]},
            ],
        }
        backend = FakeBackend(conv)
        calls = []

        def fake_gen(ctx):
            calls.append(ctx)
            return {"task_state": "active", "action": "rename", "title": "📝 数据归因｜每日采集与同步", "reason": "首轮命名"}, {}

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cfg = agy_title_pro.load_config(root)
            r1 = agy_title_pro.process_conversation(backend, fake_gen, cid, root, cfg, apply=True)
            self.assertEqual(r1["status"], "renamed")
            self.assertEqual(len(calls), 1)
            # 结论更新时重新判断，重复事件直接跳过。
            backend.conv["turns"][0]["messages"][1]["text"] = "进度 2：已完成发布"
            r2 = agy_title_pro.process_conversation(backend, fake_gen, cid, root, cfg, apply=True, from_hook=True)
            self.assertEqual(r2["status"], "kept")
            self.assertEqual(len(calls), 2)
            r3 = agy_title_pro.process_conversation(backend, fake_gen, cid, root, cfg, apply=True)
            self.assertEqual(r3["status"], "unchanged")
            self.assertEqual(len(calls), 2)

    def test_normalize_project_prefix(self):
        c1 = agy_adapter.normalize_project_prefix(
            {"action": "rename", "title": "🧩 Kite LMS 邮箱验证｜修复过期", "reason": "ok"},
            {"project_hint": "kite-lms"},
        )
        self.assertEqual(c1["title"], "🧩 邮箱验证｜修复过期")
        c2 = agy_adapter.normalize_project_prefix(
            {"action": "rename", "title": "🧩 Kite 与 Maple｜校验同步", "reason": "ok"},
            {"project_hint": "kite"},
        )
        self.assertEqual(c2["title"], "🧩 Kite 与 Maple｜校验同步")

    def test_run_py_entrypoint_status_configure_and_preserve_unknown_keys(self):
        import os
        import subprocess
        run_py = Path(__file__).resolve().parents[1] / "skills" / "agy-title-pro" / "scripts" / "run.py"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "config.json").write_text(json.dumps({"custom_flag": "keep_me"}), encoding="utf-8")
            env = {**os.environ, "AGY_TITLE_PRO_DATA": str(root)}
            self.assertEqual(agy_title_pro.DEFAULTS["model"], "gemini-4-hydrogen-low")
            self.assertEqual(agy_title_pro.load_config(root)["model"], "gemini-4-hydrogen-low")
            p1 = subprocess.run([sys.executable, str(run_py), "configure", "--model", "gemini-4-carbon-low"],
                                capture_output=True, text=True, encoding="utf-8", env=env, check=True)
            cfg = json.loads(p1.stdout)
            self.assertEqual(cfg["model"], "gemini-4-carbon-low")
            self.assertEqual(cfg["custom_flag"], "keep_me")
            p2 = subprocess.run([sys.executable, str(run_py), "pause"],
                                capture_output=True, text=True, encoding="utf-8", env=env, check=True)
            self.assertFalse(json.loads(p2.stdout)["enabled"])
            p3 = subprocess.run([sys.executable, str(run_py), "status"],
                                capture_output=True, text=True, encoding="utf-8", env=env, check=True)
            self.assertEqual(json.loads(p3.stdout)["config"]["model"], "gemini-4-carbon-low")

    def test_parse_agy_models_and_default_model_fallback(self):
        self.assertEqual(agy_title_pro.DEFAULTS["model"], "gemini-4-hydrogen-low")
        sample = (
            "\r⠋ Fetching available models...\r⠙ Fetching available models...\r"
            "gemini-4-neon-high             Gemini 4 Neon (High)\n"
            "gemini-4-carbon-low            Gemini 4 Carbon (Low)\n"
            "claude-sonnet-5-5-low          Claude Sonnet 5.5 (Low)\n"
        )
        self.assertEqual(
            agy_adapter.parse_agy_models(sample),
            ["gemini-4-neon-high", "gemini-4-carbon-low", "claude-sonnet-5-5-low"],
        )

        orig_call = agy_adapter._call_agy_model
        orig_find = agy_adapter.find_agy
        orig_list = agy_adapter.list_agy_models
        calls = []

        def fake_call(root, cid, cfg, ctx, policy_path, remaining):
            calls.append(cfg["model"])
            if cfg["model"] in (agy_adapter.DEFAULT_MODEL, "custom-missing-model"):
                raise agy_adapter.BackendError(
                    f'独立命名模型失败：invalid model selection (--model "{cfg["model"]}")'
                )
            return {"task_state": "active", "action": "rename", "title": "🧩 自动命名｜模型回退", "reason": "ok"}, {"total_tokens": 10}

        agy_adapter._call_agy_model = fake_call
        agy_adapter.find_agy = lambda explicit=None: "/usr/local/bin/agy"
        agy_adapter.list_agy_models = lambda binary, timeout=10.0: ["gemini-4-neon-high", "gemini-4-carbon-low"]
        try:
            with tempfile.TemporaryDirectory() as tmp:
                plugin_root = Path(__file__).resolve().parents[1]
                res, _ = agy_adapter.generate_title(
                    Path(tmp),
                    "cid-1",
                    {"model": agy_adapter.DEFAULT_MODEL, "model_timeout_seconds": 30},
                    {"current_title": "", "original_goal": "fix model", "recent_turns": []},
                    plugin_root,
                )
                self.assertEqual(calls, [agy_adapter.DEFAULT_MODEL, "gemini-4-carbon-low"])
                self.assertEqual(res["title"], "🧩 自动命名｜模型回退")

                calls.clear()
                with self.assertRaises(agy_adapter.BackendError):
                    agy_adapter.generate_title(
                        Path(tmp),
                        "cid-2",
                        {"model": "custom-missing-model", "model_timeout_seconds": 30},
                        {"current_title": "", "original_goal": "fix model", "recent_turns": []},
                        plugin_root,
                    )
                self.assertEqual(calls, ["custom-missing-model"])
        finally:
            agy_adapter._call_agy_model = orig_call
            agy_adapter.find_agy = orig_find
            agy_adapter.list_agy_models = orig_list


if __name__ == "__main__":
    unittest.main()
