"""Read-only discovery hints. Do not run found programs or read settings, messages or secrets."""

import argparse
import json
from pathlib import Path
import re
import shutil
import sys

sys.dont_write_bytecode = True
from path_safety import is_link


# Hints for the builder, never an allowlist or evidence that an operation worked.
HINTS = {
    "send": r"delegat|spawn|worker|subagent|dispatch|prompt|query|ask|send|launch|print|投递|派工|提问|发送",
    "read": r"response|result|output|stream|wait|poll|status|transcript|message|fetch|回执|原文|结果|状态",
    "session": r"resum|session|thread|conversation|follow|continue|chat.?id|memory|续|会话|线程",
    "target": r"agent|model|provider|profile|backend|route|effort|target|模型|档位|成员|路由",
    "scope": r"permission|sandbox|read.only|mode(?!l)|workdir|workspace|project|cwd|approval|权限|工作区|只读",
}


def tags(text):
    return [group for group, pattern in HINTS.items() if re.search(pattern, text, re.I)]


def linked(path):
    return is_link(path.lstat())


def workspace(root):
    hints = []
    for item in root.iterdir():
        if linked(item):
            continue
        if item.is_file() and re.fullmatch(r"(?:(?i:[.\w-]{0,20}(?:agents?|instructions?|rules?))|[A-Z][A-Z0-9-]{1,20})\.md", item.name):
            hints.append(item.name)
        elif item.is_dir() and item.name.startswith(".") and item.name != ".git":
            for key in ("skills", "agents", "rules", "commands", "profiles"):
                sub = item / key
                if sub.is_dir() and not linked(sub):
                    hints.append(sub.relative_to(root).as_posix() + "/")
    return sorted(hints)


def schemas(obj):
    if isinstance(obj, dict):
        obj = obj.get("result", obj)
    if isinstance(obj, dict):
        obj = obj.get("tools", [obj])
    if not isinstance(obj, list):
        raise ValueError("需要工具数组或 tools/list 结果")
    rows = []
    for entry in obj:
        tool = entry.get("function", entry)
        name = tool["name"]
        props = tool.get("inputSchema", tool.get("parameters", {})).get("properties", {})
        desc = " ".join([name, tool.get("description", ""), *props.keys()])
        rows.append({"tool": name, "fields": list(props), "hints": tags(desc)})
    return rows


def flags(help_text):
    rows = {}
    for line in help_text.splitlines():
        if not line.lstrip().startswith("-"):
            continue
        switch = re.findall(r"(?:^|[,\s|])(--?[A-Za-z][\w-]*)", re.split(r"\s{2,}", line.strip())[0])
        if not switch or re.search(r"trust|bypass|dangerous|yolo|allow-all|header|secret|token|key|endpoint|version|help", " ".join(switch), re.I):
            continue
        names = " ".join(switch)
        for group in tags(names) or tags(line):
            rows.setdefault(group, []).extend(switch)
    return {name: sorted(set(values)) for name, values in rows.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--which", action="append", default=[], metavar="NAME")
    parser.add_argument("--stdin", choices=("help", "tools"))
    args = parser.parse_args()
    report = {"workspace_hints": workspace(Path.cwd()), "verified": False, "sent": False}
    if args.which:
        report["path_hints"] = {key: shutil.which(key) for key in args.which}
    if args.stdin:
        text = sys.stdin.buffer.read().decode("utf-8-sig")
        if args.stdin == "help":
            report["flag_hints"] = flags(text)
        else:
            report["tools"] = schemas(json.loads(text))
    return report


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2))
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        sys.exit("请核对当前目录的读取权限或输入格式。未运行任何候选程序。")
