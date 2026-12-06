#!/usr/bin/env python3
"""Zero-token unit tests for hooks/stop-guard.py."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "stop-guard.py"


class StopGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.state_file = Path(self.tmpdir.name) / "state.json"
        self.audit_log = Path(self.tmpdir.name) / "audit.log"

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def run_hook(
        self,
        last_msg: str,
        session_id: str = "sess-1",
        stop_hook_active: bool = False,
        extra_env: dict[str, str] | None = None,
    ) -> dict:
        env = os.environ.copy()
        env["CODEX_STOP_GUARD_STATE_FILE"] = str(self.state_file)
        env["CODEX_STOP_GUARD_AUDIT_LOG"] = str(self.audit_log)
        env["CODEX_STOP_GUARD_MAX_RETRIES"] = "2"
        if extra_env:
            env.update(extra_env)
        payload = {
            "session_id": session_id,
            "turn_id": "turn-1",
            "cwd": str(ROOT),
            "last_assistant_message": last_msg,
            "stop_hook_active": stop_hook_active,
        }
        proc = subprocess.run(
            ["python3", str(HOOK)],
            input=json.dumps(payload, ensure_ascii=False),
            text=True,
            capture_output=True,
            env=env,
            check=True,
        )
        return json.loads(proc.stdout.strip())

    def test_blocks_bureaucratic_stall(self) -> None:
        res = self.run_hook(
            "没有把任务算了，我把它保留为未完成、权限阻塞。一个 App 都没卸载。"
        )
        self.assertEqual(res.get("decision"), "block")

    def test_blocks_incomplete_progress_pause(self) -> None:
        res = self.run_hook(
            "先在这里停一下。今天进度 425/10000，笔记已更新，状态已保存。"
        )
        self.assertEqual(res.get("decision"), "block")
        self.assertIn("425/10000", res.get("reason", ""))

    def test_blocks_waiting_for_async_task(self) -> None:
        res = self.run_hook("网页端任务还在运行，稍后回来检查并生成报告。")
        self.assertEqual(res.get("decision"), "block")

    def test_blocks_promised_fix_without_doing_it(self) -> None:
        res = self.run_hook("测试失败了，我先修这个错误。")
        self.assertEqual(res.get("decision"), "block")

    def test_blocks_promised_next_step_without_tool_call(self) -> None:
        res = self.run_hook("接下来我会检查配置文件并修改对应参数。")
        self.assertEqual(res.get("decision"), "block")

    def test_blocks_lazy_pushback_without_real_blocker(self) -> None:
        res = self.run_hook("你可以在终端运行 `ls -la` 查看目录状态。")
        self.assertEqual(res.get("decision"), "block")

    def test_allows_pushback_when_genuinely_sandbox_blocked(self) -> None:
        res = self.run_hook(
            "因沙箱限制无法访问 USB 设备，你可以在终端运行 `adb devices` 验证。"
        )
        self.assertEqual(res, {})

    def test_allows_completed_work_with_optional_suggestion(self) -> None:
        res = self.run_hook(
            "已完成修复，13 项测试全部通过。如果你想，我可以继续优化日志格式。"
        )
        self.assertEqual(res, {})

    def test_allows_completed_progress_ratio(self) -> None:
        res = self.run_hook("全部搞定，进度 100/100，所有文件已写入。")
        self.assertEqual(res, {})

    def test_allows_legitimate_login_handoff(self) -> None:
        res = self.run_hook("内置浏览器已打开登录页，请先完成登录后告诉我继续。")
        self.assertEqual(res, {})

    def test_allows_structured_json_done_and_blocks_in_progress(self) -> None:
        done_json = json.dumps(
            {
                "status": "done",
                "summary": "已修复脚本。",
                "changes": ["a.py"],
                "verification": "pytest 3 passed",
                "blocker": "",
            },
            ensure_ascii=False,
        )
        self.assertEqual(self.run_hook(done_json), {})

        partial_json = json.dumps(
            {
                "status": "in_progress",
                "summary": "改了一半。",
                "changes": ["a.py"],
                "verification": "未运行验证",
                "blocker": "",
            },
            ensure_ascii=False,
        )
        self.assertEqual(self.run_hook(partial_json).get("decision"), "block")

    def test_max_retries_prevents_ralph_loop(self) -> None:
        msg = "接下来我会修复这个问题。"
        r1 = self.run_hook(msg, session_id="loop-test", stop_hook_active=False)
        self.assertEqual(r1.get("decision"), "block")
        r2 = self.run_hook(msg, session_id="loop-test", stop_hook_active=True)
        self.assertEqual(r2.get("decision"), "block")
        r3 = self.run_hook(msg, session_id="loop-test", stop_hook_active=True)
        self.assertEqual(r3, {})

    def test_disable_env_var(self) -> None:
        res = self.run_hook(
            "接下来我会检查配置。",
            extra_env={"CODEX_STOP_GUARD_DISABLED": "1"},
        )
        self.assertEqual(res, {})


if __name__ == "__main__":
    unittest.main()
