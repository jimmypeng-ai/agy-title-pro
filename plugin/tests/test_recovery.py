import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from test_title import FakeBackend, agy_adapter as adapter, agy_title_pro as app

CID = "11111111-2222-4333-8444-555555555555"
DONE = {"action": "rename", "task_state": "done", "title": "💬 天气预报｜查询天气", "reason": "已给出结果"}
VISIBLE = "✓ 天气预报 · 查询天气"


@patch("time.sleep", return_value=None)
class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        app.atomic_json(self.root / "config.json", {"language": "zh-CN"})
        self.config = app.load_config(self.root)
        self.conv = {"name": "old", "turns": [
            {"id": str(i), "messages": [{"role": "user", "text": "查询天气"}]}
            for i in range(4)]}
        self.backend = FakeBackend(self.conv)
        self.model = Mock(side_effect=[app.ModelTimeout("timeout"), (DONE, {})])

    def process(self, hook=True, apply=True):
        return app.process_conversation(self.backend, self.model, CID, self.root,
                                        self.config, from_hook=hook, apply=apply)

    def test_timeout_recovers_once(self, sleep):
        result = self.process()
        self.assertEqual(result["timeout_retries"], 1)
        self.assertEqual(self.backend.renamed_to, [VISIBLE])
        self.assertEqual(len(self.model.call_args.args[0]["recent_turns"]), 2)
        self.assertEqual(self.process()["status"], "unchanged")
        self.assertEqual(self.model.call_count, 2)

    def test_second_timeout_leaves_original(self, sleep):
        self.model.side_effect = app.ModelTimeout("timeout")
        self.assertEqual(self.process()["status"], "timeout_exhausted")
        self.assertEqual(self.model.call_count, 2)
        self.assertFalse(self.backend.renamed_to)

    def test_manual_rename_during_backoff(self, sleep):
        def interrupt(ctx):
            self.backend.conv["name"] = "我设置的名字"
            raise app.ModelTimeout()
        self.model.side_effect = interrupt
        self.assertEqual(self.process()["status"], "stale_result")
        self.assertEqual(self.model.call_count, 1)
        self.assertFalse(self.backend.renamed_to)

    def test_new_message_cancels_retry(self, sleep):
        def interrupt(ctx):
            self.backend.conv["turns"][-1]["messages"][0]["text"] = "换一个问题"
            raise app.ModelTimeout()
        self.model.side_effect = interrupt
        self.assertEqual(self.process()["status"], "stale_result")
        self.assertEqual(self.model.call_count, 1)

    def test_preview_does_not_retry(self, sleep):
        with self.assertRaises(app.ModelTimeout):
            self.process(hook=False, apply=False)
        self.assertEqual(self.model.call_count, 1)

    def test_opt_out(self, sleep):
        self.config["retry_on_timeout"] = False
        with self.assertRaises(app.ModelTimeout):
            self.process()
        self.assertEqual(self.model.call_count, 1)

    def test_partial_json_and_process_timeout(self, sleep):
        partial = json.dumps({"finished_reason": "print_timeout", "status": "SUCCESS",
                              "response": json.dumps(DONE)})
        with patch.object(adapter, "find_agy", return_value="agy"), patch.object(
            adapter.subprocess, "run", side_effect=[subprocess.CompletedProcess([], 0, partial),
                                                    subprocess.TimeoutExpired("agy", 10)]):
            for _ in range(2):
                with self.assertRaises(app.ModelTimeout):
                    adapter._call_agy_model(self.root, CID, self.config, {},
                                            app.PLUGIN_ROOT / "prompts/naming.md", 10)
        self.assertEqual(app.usage_report(self.root)["totals"]["failed"], 2)

    def test_service_recheck_after_lost_response(self, sleep):
        backend = adapter.AntigravityBackend(self.root)
        backend.ls_address = backend.csrf_token = "mock"
        backend._rpc = Mock(side_effect=[{"annotations": {"title": "old"}},
            adapter.BackendError("connection lost"), {"annotations": {"title": VISIBLE}}])
        self.assertEqual(backend.rename(CID, VISIBLE, expected_title="old"), "conversation_service")
        self.assertEqual([c.args[0] for c in backend._rpc.call_args_list].count("UpdateConversation"), 1)
        self.assertFalse(backend._pbtxt_path(CID).exists())

    def test_fallback_reconciliation(self, sleep):
        backend = self.backend = adapter.AntigravityBackend(self.root)
        backend.ls_address = backend.csrf_token = "mock"
        backend._rpc = Mock(side_effect=adapter.BackendError("offline"))
        backend._read_db_meta = Mock(return_value={"db_title":"old"})
        path = backend._transcript_path(CID)
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"type":"USER_INPUT", "content":"查询天气"}))
        self.model.side_effect = [(DONE, {})]
        self.assertEqual(self.process()["desktop_sync"], "pending")
        self.assertEqual(backend.annotation_title(CID), VISIBLE)
        remote = {"title": "old"}
        def rpc(method, data):
            if method == "UpdateConversation":
                remote.update(data["annotations"])
            return {"annotations": dict(remote)}
        backend._rpc = rpc
        self.assertEqual(self.process()["status"], "unchanged")
        self.assertEqual(remote["title"], VISIBLE)
        self.assertNotIn("sync_pending", app.read_json(app.state_path(self.root, CID)))
        self.assertEqual(self.model.call_count, 1)

    def test_fallback_preserves_manual_edit(self, sleep):
        backend = adapter.AntigravityBackend(self.root)
        backend.ls_address = ""
        path = backend._pbtxt_path(CID)
        path.parent.mkdir()
        path.write_text('title:"manual" pinned:true')
        with self.assertRaises(app.ModelSkipped):
            backend.rename(CID, VISIBLE, expected_title="old")
        self.assertEqual(path.read_text(), 'title:"manual" pinned:true')
