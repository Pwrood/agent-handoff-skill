"""Small text-only adapters. Never build a shell command or pick a different model."""

import json
import os
from pathlib import Path
import re
import subprocess


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def executable(via, binary):
    path = Path(binary or "")
    require(path.suffix.lower() not in {".cmd", ".bat", ".ps1"},
            "不接受 .cmd/.bat/.ps1 批处理封装；请指向底层原生可执行文件，或改用 host / adapter 接入")
    require(path.is_absolute() and path.is_file(), "请提供已核对的客户端绝对路径 --bin")
    require(path.name.lower() in {via, via + ".exe"}, "客户端名称与分工不符，不接受命令串或批处理")
    return str(path)


def command(role, binary, session, once):
    via, model = role["via"], role["model"]
    args = [executable(via, binary)]
    effort = role.get("effort")
    if via == "codex":
        args += ["exec", "--sandbox", "read-only", "--json", "--skip-git-repo-check", "-m", model]
        if effort:
            args += ["-c", "model_reasoning_effort=" + json.dumps(effort)]
        if once:
            args += ["--ephemeral"]
        if session:
            args += ["resume", session]
        return args + ["-"]
    if via == "agy":
        args += ["--input-format", "stream-json", "--output-format", "stream-json",
                 "--mode", "plan", "--sandbox", "--disable-slash-commands",
                 "--print-timeout", "120s", "--model", model, "--log-file", os.devnull]
        if session:
            args += ["--conversation", session]
    elif via == "claude":
        args += ["-p", "--output-format", "json", "--model", model, "--tools", "",
                 "--strict-mcp-config", "--disable-slash-commands"]
        if session:
            args += ["--resume", session]
    else:
        raise ValueError("该入口请由宿主派发，或使用手动接力")
    if effort:
        args += ["--effort", effort]
    return args


def decode(via, data):
    if via == "claude":
        result = json.loads(data)
        require(result.get("type") == "result" and result.get("subtype") == "success"
                and not result.get("is_error"), "Claude Code 未返回成功终态")
        return result.get("session_id"), result.get("result"), result.get("usage")
    lines = [json.loads(line) for line in data.splitlines() if line.strip()]
    if via == "agy":
        results = [line["result"] for line in lines if line.get("event") == "result"]
        require(len(results) == 1 and results[0].get("status") == "SUCCESS",
                "agy 未返回唯一成功终态")
        result = results[0]
        return result.get("conversation_id"), result.get("response"), result.get("usage")
    starts = [line.get("thread_id") for line in lines if line.get("type") == "thread.started"]
    ends = [line for line in lines if line.get("type") == "turn.completed"]
    messages = [line["item"].get("text") for line in lines if line.get("type") == "item.completed"
                and line["item"].get("type") == "agent_message"]
    require(len(starts) == len(ends) == 1 and messages and
            not any(line.get("type") in ("error", "turn.failed") for line in lines),
            "Codex 未返回唯一完整回合")
    return starts[0], messages[-1], ends[0].get("usage")


def invoke(via, args, prompt, expected):
    if via == "agy":
        prompt = json.dumps({"event": "user", "message": {"content": prompt}}, ensure_ascii=False) + "\n"
    try:
        result = subprocess.run(args, input=prompt.encode(), capture_output=True, timeout=150)
    except subprocess.TimeoutExpired:
        raise ValueError("客户端超时，实际完成状态未知") from None
    if result.returncode:
        # Never echo stderr which can include user content, credentials or account details.
        errors = (result.stderr + result.stdout).lower()
        hint = next((label for needle, label in [(b"quota", "额度"), (b"rate limit", "限流"),
                    (b"login", "登录"), (b"permission", "权限"), (b"unknown flag", "参数版本"),
                    (b"unknown option", "参数版本"), (b"unexpected argument", "参数版本")]
                    if needle in errors), "查看客户端原记录")
        raise ValueError(f"{via} 退出码 {result.returncode}，排查方向为{hint}")
    data = result.stdout.decode("utf-8-sig")
    if via == "adapter":
        reply = json.loads(data)
        require(reply.get("id") == json.loads(prompt)["id"] and reply.get("state") == "completed"
                and reply.get("kind") == "original", "适配结果缺少匹配的请求号、完成状态或原文")
        session, answer, usage = reply.get("session"), reply.get("answer"), reply.get("usage")
    else:
        session, answer, usage = decode(via, data)
    return validate_result(via, session, answer, {} if usage is None else usage, expected)


def validate_result(via, session, answer, usage, expected):
    if via == "adapter":
        require(session is None or (isinstance(session, str) and session.strip() and "\0" not in session),
                "会话号无效")
    else:
        require(isinstance(session, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,180}", session),
                "缺少有效会话编号")
    require(not expected or session == expected, "返回了不同的会话，不能当作续聊")
    require(isinstance(answer, str) and answer.strip(), "回复为空")
    require(isinstance(usage, dict), "usage 需要 JSON 对象")
    counts = {k: v for k, v in usage.items() if k.endswith("tokens") and type(v) is int}
    return session, answer, counts
