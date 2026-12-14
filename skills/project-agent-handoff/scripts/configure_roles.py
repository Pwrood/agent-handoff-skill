"""Preview or create project-scoped native role files from a UTF-8 JSON spec."""

import argparse
import json
from pathlib import Path
import re
import stat
import sys
from textwrap import dedent
import tomllib

sys.dont_write_bytecode = True
from path_safety import is_link


ROLE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")
WINDOWS_DEVICE = re.compile(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", re.IGNORECASE)
TOOL_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")
CLAUDE_DEFAULT_TOOLS = ("Read", "Glob", "Grep")
CLAUDE_NAME_FIELD = re.compile(r"""^(?:name|"name"|'name')[ \t]*:[ \t]*(.*)$""", re.MULTILINE)
CLAUDE_QUOTED_NAME = re.compile(r"""("(?:[^"\\]|\\.)*"|'(?:[^']|'')*')[ \t]*(?:#.*)?""")
ESCAPED_LITERAL_CHARACTERS = re.compile(r"[\x7f-\x9f\u2028\u2029\ufffe\uffff]")


def quoted(value):
    # JSON's quoted strings also work here as TOML basic and YAML double-quoted strings.
    return ESCAPED_LITERAL_CHARACTERS.sub(
        lambda match: f"\\u{ord(match[0]):04x}", json.dumps(value, ensure_ascii=False)
    )


def unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"JSON 字段重复：{key}")
        result[key] = value
    return result


def load_roles(path, host):
    try:
        spec = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_json_object)
    except json.JSONDecodeError as error:
        position = f"第 {error.lineno} 行，第 {error.colno} 列"
        raise ValueError(f"{path} 的 JSON 格式有误：{error.msg}（{position}）") from error
    if not isinstance(spec, dict) or set(spec) != {"roles"}:
        raise ValueError("角色清单需要一个只包含 roles 的 JSON 对象")
    entries = spec["roles"]
    if not isinstance(entries, list) or not entries:
        raise ValueError("角色清单需要一个 JSON 对象，且 roles 是非空数组")

    rendered = {}
    for index, role in enumerate(entries, start=1):
        label = f"roles 第 {index} 项"
        if not isinstance(role, dict) or role.keys() - {"name", "description", "instructions", "model", "tools"}:
            raise ValueError(f"{label} 需要一个只含已支持字段的对象")
        name = role.get("name")
        if not isinstance(name, str) or not ROLE_NAME.fullmatch(name) or WINDOWS_DEVICE.fullmatch(name):
            raise ValueError(
                f"{label} 的 name 需用 1–128 个英文字母、数字、下划线或连字符，"
                "以字母或数字开头，且不能使用系统保留名"
            )
        key = name.casefold()
        if key in rendered:
            raise ValueError(f"{label} 的角色名重复：{name}")

        description = role.get("description")
        instructions = role.get("instructions")
        if not all(
            isinstance(value, str) and value.strip() and "\0" not in value
            for value in (description, instructions)
        ):
            raise ValueError(f"{label} 的 description 和 instructions 都需要非空文本")
        if "\r" in instructions:
            instructions = instructions.replace("\r\n", "\n").replace("\r", "\n")
        model = role.get("model")
        if model is not None and (not isinstance(model, str) or any(ord(char) < 32 for char in model.strip())):
            raise ValueError(f"{label} 的 model 需要单行字符串或 null")
        model = model.strip() if model else ""

        if host == "codex":
            if "tools" in role:
                raise ValueError(f"{label} 的 tools 仅支持 Claude Code。Codex 角色沿用父会话的权限")
            fields = {"name": name, "description": description, "developer_instructions": instructions}
            if model and model != "inherit":
                fields["model"] = model
            contents = "".join(f"{field} = {quoted(value)}\n" for field, value in fields.items())
        else:
            tools = role.get("tools", CLAUDE_DEFAULT_TOOLS)
            if "tools" in role and (
                not isinstance(tools, list)
                or not tools
                or not all(isinstance(tool, str) and TOOL_NAME.fullmatch(tool) for tool in tools)
                or len(set(tools)) != len(tools)
            ):
                raise ValueError(f"{label} 的 tools 需要非空数组，每项为单个工具名，且不重复")
            tool_list = ", ".join(quoted(tool) for tool in tools)
            contents = (
                f"---\nname: {quoted(name)}\ndescription: {quoted(description)}\n"
                f"tools: [{tool_list}]\nmodel: {quoted(model or 'inherit')}\n---\n\n"
                f"{instructions}"
            )
            if not contents.endswith("\n"):
                contents += "\n"
        rendered[key] = (name, contents.encode("utf-8"))
    return rendered


def path_info(path):
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def check_directory(path):
    info = path_info(path)
    if info is not None and (is_link(info) or not stat.S_ISDIR(info.st_mode)):
        raise ValueError(f"配置目录需要是项目内的普通目录：{path}")
    return info is not None


def existing_name(host, contents, path):
    try:
        text = contents.decode("utf-8-sig")
        if host == "codex":
            return tomllib.loads(text).get("name")
        header = text.split("\n", 1)
        if len(header) < 2 or header[0].rstrip() != "---":
            return None
        frontmatter = re.split(r"^---[ \t]*$", header[1], maxsplit=1, flags=re.MULTILINE)
        if len(frontmatter) < 2:
            return None
        names = CLAUDE_NAME_FIELD.findall(dedent(frontmatter[0]))
        if len(names) == 1:
            matched = CLAUDE_QUOTED_NAME.fullmatch(names[0])
            if matched:
                value = matched.group(1)
                if value.startswith('"'):
                    return json.loads(value)
                return value[1:-1].replace("''", "'")
            value = re.split(r"[ \t]+#", names[0], maxsplit=1)[0].rstrip()
            if value and value[0] not in """!&*|>{}[]'"#%@\x60""":
                return value
        raise ValueError("无法可靠读取 YAML 头的 name，请核对现有角色")
    except ValueError as error:
        raise ValueError(f"{path}：{error}") from error


def configure(args):
    roles = load_roles(args.spec, args.host)
    if not check_directory(args.project):
        raise ValueError(f"项目根必须是已有目录：{args.project}")
    project = args.project.resolve(strict=True)
    base = project / (".codex" if args.host == "codex" else ".claude")
    target = base / "agents"
    suffix = ".toml" if args.host == "codex" else ".md"
    check_directory(base)
    folders = [target] if check_directory(target) else []
    conflicts = set()
    reused = {}
    while folders:
        folder = folders.pop()
        for path in folder.iterdir():
            info = path.lstat()
            role_file = path.suffix.lower() == suffix
            filename_key = path.stem.casefold() if folder == target and role_file else ""
            if is_link(info):
                if args.host == "claude" or role_file:
                    conflicts.add(path)
                continue
            if filename_key not in roles and stat.S_ISDIR(info.st_mode) and args.host == "claude":
                folders.append(path)
                continue
            if not role_file or not stat.S_ISREG(info.st_mode):
                if filename_key in roles:
                    conflicts.add(path)
                continue

            contents = path.read_bytes().replace(b"\r\n", b"\n")
            name = existing_name(args.host, contents, path)
            name_key = name.casefold() if isinstance(name, str) else ""
            for key in {filename_key, name_key} & roles.keys():
                if key in reused or path.suffix != suffix or contents != roles[key][1]:
                    conflicts.add(path)
                else:
                    reused[key] = path

    if conflicts:
        for path in sorted(conflicts):
            print(f"现有路径有冲突，请先核对 {path.relative_to(project)}", file=sys.stderr)
        return 2

    for key, (name, contents) in roles.items():
        if key in reused:
            print(f"可复用 {reused[key].relative_to(project)}")
            continue
        path = target / f"{name}{suffix}"
        if args.apply:
            check_directory(base)
            base.mkdir(exist_ok=True)
            check_directory(target)
            target.mkdir(exist_ok=True)
            with path.open("xb") as stream:
                stream.write(contents)
            print(f"已创建 {path.relative_to(project)}")
        else:
            print(f"拟创建 {path.relative_to(project)}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", choices=("codex", "claude"), required=True)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--spec", type=Path, required=True, help="UTF-8 JSON file containing a roles array")
    parser.add_argument("--apply", action="store_true", help="create missing files after conflict checks")
    args = parser.parse_args()
    try:
        return configure(args)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
