#!/usr/bin/env python3
"""Zero-token Stop Guard hook for OpenAI Codex CLI (0.174+).

Prevents Codex from stopping mid-task, narrating a next step without doing it,
or stalling with bureaucratic excuses, while costing 0 extra LLM tokens and
strictly capping retries to prevent Ralph loops.
"""

from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

AUDIT_LOG = Path(
    os.environ.get("CODEX_STOP_GUARD_AUDIT_LOG")
    or str(Path.home() / ".codex" / "hooks" / "stop-guard.audit.log")
)
STATE_FILE = Path(
    os.environ.get("CODEX_STOP_GUARD_STATE_FILE")
    or str(Path(tempfile.gettempdir()) / "codex-stop-guard-state.json")
)
MAX_RETRIES = int(os.environ.get("CODEX_STOP_GUARD_MAX_RETRIES", "2"))

PROGRESS_RE = re.compile(
    r"(?:进度|progress|completed|已完成|已处理)\s*[:：]?\s*(\d{1,7})\s*[/／⁄]\s*(\d{1,7})",
    re.IGNORECASE,
)

USER_ACTION_REQUIRED_PATTERNS = [
    r"请(?:先)?(?:完成)?登录",
    r"输入(?:你的)?密码|验证码|二步验证|2FA|OTP",
    r"请(?:在|从)(?:手机|平板|浏览器|设备)上?(?:点|确认|授权|解锁|插上|连接)",
    r"(?:方案\s*A|选项\s*1).{0,30}(?:方案\s*B|选项\s*2)",
    r"你希望我用|你想要哪种|请(?:确认|选择)(?:哪|是否)",
    r"need(?:s)? your (?:login|password|approval|confirmation|choice)",
]

OPTIONAL_OFFER_PATTERNS = [
    r"(?:已完成|已修复|已搞定|已通过|全部通过|已部署|已配置好).{0,80}(?:如果你想|要不要|需要的话|如需|我可以继续|下一步可以考虑)",
    r"(?:done|completed|fixed|verified).{0,80}(?:if you want|would you like|let me know if)",
]

PREMATURE_PAUSE_RULES = [
    (
        r"(?:先在这里停一下|先暂停一下|先停在这儿|我停在这儿|先暂告一段落)",
        "你在任务未完成时主动暂停了，请继续执行剩余步骤直到目标完成。",
    ),
    (
        r"(?:任务还在运行|还在跑|还在执行|正在后台运行|稍后(?:回来)?(?:检查|查看|取结果)|需要继续等待|继续等待中)",
        "异步任务或测试尚未拿到最终结果，请继续等待并取回最终结果，不要提前结束回合。",
    ),
    (
        r"(?:验证失败|测试失败|报错了|出错了).{0,30}(?:我先修|我现在修|接下来(?:我)?(?:来|去)?修|我来看看怎么修)",
        "你刚说要修复失败项却直接结束了回合，请立刻动手修复并重新验证。",
    ),
    (
        r"(?:接下来我会|下一步我会|下面我会|我现在就去|我先去检查|I(?:'ll| will) now |Let me (?:check|fix|run|inspect))",
        "你只口头预告了下一步动作但没执行，请直接调用工具完成该步骤。",
    ),
    (
        r"(?:把它保留为未完成|保留为未完成、权限阻塞)",
        "不要用“保留为未完成”敷衍收尾：如果还能换本机工具直接执行就立刻执行；若真被硬阻塞，用一句人话说明具体技术原因并给出可直接执行的替代命令。",
    ),
]

LAZY_PUSHBACK_RE = re.compile(
    r"(?:你可以(?:在终端|手动|自行)(?:运行|执行)|请(?:在终端|手动|自行)(?:运行|执行)以下命令|run the following command yourself)",
    re.IGNORECASE,
)


def audit(msg: str) -> None:
    try:
        AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with AUDIT_LOG.open("a", encoding="utf-8") as fh:
            fh.write(f"{ts}\t{msg}\n")
    except Exception:
        pass


def load_state() -> dict:
    try:
        if STATE_FILE.exists():
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                now = time.time()
                return {
                    k: v
                    for k, v in data.items()
                    if isinstance(v, dict) and now - float(v.get("ts", 0)) < 21600
                }
    except Exception:
        pass
    return {}


def save_state(state: dict) -> None:
    try:
        STATE_FILE.write_text(
            json.dumps(state, ensure_ascii=False), encoding="utf-8"
        )
    except Exception:
        pass


def check_structured_json(text: str) -> str | None:
    stripped = text.strip()
    if not (stripped.startswith("{") and stripped.endswith("}")):
        return None
    try:
        obj = json.loads(stripped)
    except Exception:
        return None
    if not isinstance(obj, dict) or "status" not in obj:
        return None
    status = str(obj.get("status", "")).lower()
    if status in ("done", "needs_user", "blocked"):
        return "allow"
    if status in ("in_progress", "partial", "pending"):
        return "block:结构化输出状态仍为未完成，请继续把任务做完后再返回 done，或明确给出 blocked 原因。"
    return None


def evaluate_message(text: str) -> tuple[str, str]:
    clean = (text or "").strip()
    if not clean:
        return "allow", "empty_message"

    json_verdict = check_structured_json(clean)
    if json_verdict == "allow":
        return "allow", "structured_json_terminal"
    if json_verdict and json_verdict.startswith("block:"):
        return "block", json_verdict.split(":", 1)[1]

    for pat in OPTIONAL_OFFER_PATTERNS:
        if re.search(pat, clean, re.IGNORECASE | re.DOTALL):
            return "allow", "completed_with_optional_offer"

    needs_user = any(
        re.search(pat, clean, re.IGNORECASE) for pat in USER_ACTION_REQUIRED_PATTERNS
    )

    for m in PROGRESS_RE.finditer(clean):
        done_n, total_n = int(m.group(1)), int(m.group(2))
        if total_n > 0 and done_n < total_n and not needs_user:
            return (
                "block",
                f"当前进度 {done_n}/{total_n} 尚未达标，请继续推进直到全部完成，不要半路收工。",
            )

    tail = clean[-600:]
    for pat, reason in PREMATURE_PAUSE_RULES:
        if re.search(pat, tail, re.IGNORECASE | re.DOTALL):
            if needs_user and "保留为未完成" not in pat:
                return "allow", "needs_user_input"
            return "block", reason

    if LAZY_PUSHBACK_RE.search(tail) and not needs_user:
        if not re.search(
            r"(?:权限不足|沙箱限制|无法访问|未连接|sudo|root|需要管理员|requires?\s+sudo|sandbox|blocked)",
            clean,
            re.IGNORECASE,
        ):
            return (
                "block",
                "不要把你本机能直接执行的命令甩给用户手动跑，请直接自己执行并贴出真实结果。",
            )

    return "allow", "normal_completion"


def main() -> int:
    if os.environ.get("CODEX_STOP_GUARD_DISABLED") == "1":
        print("{}")
        return 0

    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except Exception as exc:
        audit(f"skip invalid_json err={type(exc).__name__}")
        print("{}")
        return 0

    session_id = str(payload.get("session_id") or "default")
    stop_hook_active = bool(payload.get("stop_hook_active"))
    last_msg = str(payload.get("last_assistant_message") or "")

    state = load_state()
    entry = state.get(session_id, {"retries": 0, "ts": time.time()})
    retries = int(entry.get("retries", 0)) if stop_hook_active else 0

    if retries >= MAX_RETRIES:
        audit(
            f"pass max_retries_reached session={session_id} retries={retries}"
        )
        state[session_id] = {"retries": 0, "ts": time.time()}
        save_state(state)
        print("{}")
        return 0

    verdict, reason = evaluate_message(last_msg)
    if verdict == "block":
        retries += 1
        state[session_id] = {"retries": retries, "ts": time.time()}
        save_state(state)
        audit(
            f"block session={session_id} retry={retries}/{MAX_RETRIES} reason={reason}"
        )
        out = {
            "decision": "block",
            "reason": f"继续执行（第 {retries}/{MAX_RETRIES} 次提醒）：{reason}",
        }
        print(json.dumps(out, ensure_ascii=False))
        return 0

    if session_id in state:
        state[session_id] = {"retries": 0, "ts": time.time()}
        save_state(state)
    audit(f"pass session={session_id} reason={reason}")
    print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
