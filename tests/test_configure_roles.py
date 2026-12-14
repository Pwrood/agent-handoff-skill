"""CLI regression tests. PyYAML is used only to validate the output independently."""

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import tomllib
from types import SimpleNamespace
import unittest
from unittest.mock import patch

try:
    import yaml
except ImportError:
    yaml = None


TESTS = Path(__file__).resolve().parent
SCRIPT = TESTS.parent / "skills/project-agent-handoff/scripts/configure_roles.py"
sys.path.insert(0, str(SCRIPT.parent))
import configure_roles


def role(name, **fields):
    return {
        "name": name,
        "description": "提问：带引号的「依赖」 # 注释\n第二行 💡",
        "instructions": "查样本路径 示例目录\\原始文件\\稿子，并保留依据。\n---\n查看第二页。",
        **fields,
    }


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(dir=TESTS)
        self.case = Path(directory.name).resolve()
        self.assertTrue(self.case.is_relative_to(TESTS))
        self.addCleanup(directory.cleanup)
        self.project = self.case / "样本项目"
        self.project.mkdir()
        self.spec = self.case / "角色清单.json"

    def command(self, host, roles=None, *, apply=False, expected=0):
        if roles is not None:
            self.spec.write_text(json.dumps({"roles": roles}, ensure_ascii=False), encoding="utf-8")
        command = [
            sys.executable, "-B", str(SCRIPT), "--host", host,
            "--project", str(self.project), "--spec", str(self.spec),
        ]
        if apply:
            command.append("--apply")
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            encoding="utf-8",
            env={**os.environ, "TMP": str(self.case), "TEMP": str(self.case), "PYTHONUTF8": "1"},
        )
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result

    def test_codex_preview_apply_and_reuse(self):
        self.spec.write_text(json.dumps({"roles": [
            role("source-mapper", instructions="保留制表符\t、控制符\x7f\x84 和原文💡"),
            role("footnote_check", model="sample-model"), role("outline-v2", model="   "),
            role("reader", model="inherit"),
        ]}, ensure_ascii=False), encoding="utf-8-sig")
        preview = self.command("codex")
        self.assertEqual(preview.stdout.count("拟创建"), 4)
        self.assertEqual(list(self.project.iterdir()), [])
        self.assertEqual(self.command("codex", apply=True).stdout.count("已创建"), 4)
        agents = self.project / ".codex" / "agents"
        generated = {path.stem: tomllib.loads(path.read_text(encoding="utf-8")) for path in agents.iterdir()}
        description = role("unused")["description"]
        self.assertEqual(generated["source-mapper"], {
            "name": "source-mapper",
            "description": description,
            "developer_instructions": "保留制表符\t、控制符\x7f\x84 和原文💡",
        })
        self.assertEqual(generated["footnote_check"]["model"], "sample-model")
        self.assertNotIn("model", generated["outline-v2"])
        self.assertNotIn("model", generated["reader"])
        existing = agents / "reader.toml"
        crlf_copy = existing.read_bytes().replace(b"\n", b"\r\n")
        existing.write_bytes(crlf_copy)
        reuse = self.command("codex", apply=True)
        self.assertEqual(reuse.stdout.count("可复用"), 4)
        self.assertEqual(existing.read_bytes(), crlf_copy)

    def test_claude_generated_fields_with_standard_library(self):
        # The generator writes one JSON string or array per field. Check that narrow
        # contract even when the separate full YAML parser is unavailable.
        entries = [role("review", description='多行\n带引号 " \u2028 标点'),
                   role("edit", model="specified", tools=["Read", "Write"])]
        self.command("claude", entries, apply=True)
        for entry in entries:
            path = self.project / ".claude" / "agents" / (entry["name"] + ".md")
            opening, header, body = path.read_text(encoding="utf-8").split("---\n", 2)
            self.assertEqual(opening, "")
            lines = header.splitlines()
            self.assertEqual(len(lines), 4)
            fields = {key: json.loads(value) for key, value in (line.split(": ", 1) for line in lines)}
            self.assertEqual(fields, {
                "name": entry["name"], "description": entry["description"],
                "model": entry.get("model", "inherit"),
                "tools": entry.get("tools", ["Read", "Glob", "Grep"]),
            })
            self.assertEqual(body, "\n" + entry["instructions"] + "\n")
        self.assertEqual(self.command("claude", apply=True).stdout.count("可复用"), 2)

    @unittest.skipIf(yaml is None, 'PyYAML is optional')
    def test_claude_valid_yaml_and_explicit_tool_default(self):
        explicit = role("merge-plans", model="sonnet", tools=["Read", "Write", "mcp__workspace__find"])
        default = role("table-scan", description='引号 " \x7f\x84 和跨行 \u2028 标点…', model=None)
        self.command("claude", [explicit, default], apply=True)
        for entry, expected_model, expected_tools in (
            (explicit, "sonnet", explicit["tools"]),
            (default, "inherit", ["Read", "Glob", "Grep"]),
        ):
            path = self.project / ".claude" / "agents" / f"{entry['name']}.md"
            opening, frontmatter, instructions = path.read_text(encoding="utf-8").split("---\n", 2)
            self.assertEqual(opening, "")
            self.assertEqual(yaml.safe_load(frontmatter), {
                "name": entry["name"],
                "description": entry["description"],
                "model": expected_model,
                "tools": expected_tools,
            })
            self.assertEqual(instructions, f"\n{entry['instructions']}\n")
        self.assertEqual(self.command("claude", apply=True).stdout.count("可复用"), 2)

    def test_same_filename_conflict_stops_every_new_file(self):
        for host, target_dir, suffix, initial in (
            ("codex", ".codex", "toml", b'name = "taken"\ndescription = "preexisting"\n'),
            ("claude", ".claude", "md", b"---\nname: taken\ndescription: preexisting\n---\n"),
        ):
            with self.subTest(host=host):
                agents = self.project / target_dir / "agents"
                agents.mkdir(parents=True)
                existing = agents / f"taken.{suffix}"
                existing.write_bytes(initial)
                result = self.command(host, [role("create-later"), role("taken")], apply=True, expected=2)
                self.assertIn(existing.name, result.stderr)
                self.assertEqual(list(agents.iterdir()), [existing])
                self.assertEqual(existing.read_bytes(), initial)

    def test_codex_role_identity_uses_name_field(self):
        agents = self.project / ".codex" / "agents"
        agents.mkdir(parents=True)
        existing = agents / "something-different.toml"
        existing.write_text("'name' = 'reconcile-v3' # a different filename\n", encoding="utf-8")
        result = self.command("codex", [role("reconcile-v3"), role("another")], apply=True, expected=2)
        self.assertIn(existing.name, result.stderr)
        self.assertEqual(list(agents.iterdir()), [existing])

    def test_claude_name_conflict_in_nested_directory(self):
        agents = self.project / ".claude" / "agents"
        nested = agents / "roles"
        nested.mkdir(parents=True)
        existing = nested / "special.md"
        original = """---\n'name': "draft-check" # quoted name\ndescription: existing\n---\nbody\n"""
        existing.write_text(original, encoding="utf-8")
        result = self.command("claude", [role("draft-check"), role("another")], apply=True, expected=2)
        self.assertIn(existing.name, result.stderr)
        self.assertEqual(list(agents.iterdir()), [nested])
        self.assertEqual(existing.read_text(encoding="utf-8"), original)

    def test_identical_role_at_alternate_filename_can_be_reused(self):
        roles = [role("diagram-check")]
        self.command("claude", roles, apply=True)
        agents = self.project / ".claude" / "agents"
        existing = agents / "diagram-check.md"
        alias = agents / "different-filename.md"
        existing.rename(alias)
        reuse = self.command("claude", apply=True)
        self.assertIn("可复用", reuse.stdout)
        self.assertIn(alias.name, reuse.stdout)
        self.assertFalse(existing.exists())
        existing.write_bytes(alias.read_bytes())
        self.command("claude", apply=True, expected=2)

    def test_invalid_specs_leave_the_project_untouched(self):
        for host, roles, bad_field in (
            ("codex", [], "非空数组"),
            ("codex", [role("../escape")], "name"),
            ("codex", [role("LPT9")], "系统保留名"),
            ("codex", [role("mirror"), role("Mirror")], "重复"),
            ("codex", [role("notes", description=" \n")], "description"),
            ("codex", [role("notes", instructions=False)], "instructions"),
            ("codex", [role("notes", model=12)], "model"),
            ("codex", [role("notes", model="model\nalias")], "model"),
            ("codex", [role("notes", tools=["Read"])], "tools"),
            ("claude", [role("notes", tools=[])], "tools"),
            ("claude", [role("notes", tools=["Read, Write"])], "tools"),
            ("claude", [role("notes", tools=["Read", "Read"])], "tools"),
            ("claude", [role("notes", toolz=["Read"])], "已支持字段"),
        ):
            with self.subTest(host=host, spec=roles):
                result = self.command(host, roles, apply=True, expected=1)
                self.assertIn(bad_field, result.stderr)
                self.assertEqual(list(self.project.iterdir()), [])
        self.spec.write_text('{"roles":[],"roles":[]}', encoding="utf-8")
        self.assertIn("JSON 字段重复", self.command("codex", apply=True, expected=1).stderr)
        self.spec.write_text('{"roles":', encoding="utf-8")
        self.assertIn("JSON 格式有误", self.command("codex", apply=True, expected=1).stderr)
        self.assertEqual(list(self.project.iterdir()), [])

    def directory_link(self, link, destination):
        try:
            link.symlink_to(destination, target_is_directory=True)
        except OSError:
            if os.name != "nt":
                raise
            completed = subprocess.run(
                ["cmd.exe", "/c", "mklink", "/J", str(link), str(destination)],
                check=False, capture_output=True,
                env={**os.environ, "TMP": str(self.case), "TEMP": str(self.case)},
            )
            self.assertEqual(completed.returncode, 0, repr(completed.stdout + completed.stderr))
            self.addCleanup(link.rmdir)

    def test_config_directory_links_cannot_redirect_writes(self):
        outside = self.case / "配置目录外面"
        outside.mkdir()
        self.directory_link(self.project / ".codex", outside)
        claude = self.project / ".claude"
        claude.mkdir()
        self.directory_link(claude / "agents", outside)
        for host in ("codex", "claude"):
            with self.subTest(host=host):
                result = self.command(host, [role("cannot-escape")], apply=True, expected=1)
                self.assertIn("普通目录", result.stderr)
        self.assertEqual(list(outside.iterdir()), [])

    def test_cloud_directories_and_reparse_guards(self):
        for tag in (0x9000001A, 0x9000101A, 0xA0000003, 0xA000000C, 0, None):
            info = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
            if tag is not None:
                info.st_reparse_tag = tag
            with self.subTest(tag=tag), patch.object(Path, "lstat", return_value=info):
                if tag in (0x9000001A, 0x9000101A):
                    self.assertTrue(configure_roles.check_directory(self.project))
                else:
                    with self.assertRaisesRegex(ValueError, "普通目录"):
                        configure_roles.check_directory(self.project)

    def test_linked_role_path_prevents_batch(self):
        outside = self.case / "配置目录外面"
        outside.mkdir()
        marker = outside / "marker"
        marker.write_bytes(b"unchanged")
        agents = self.project / ".claude" / "agents"
        agents.mkdir(parents=True)
        linked = agents / "outside.md"
        self.directory_link(linked, outside)
        result = self.command("claude", [role("another"), role("outside")], apply=True, expected=2)
        self.assertIn(linked.name, result.stderr)
        self.assertEqual(list(agents.iterdir()), [linked])
        self.assertEqual(list(outside.iterdir()), [marker])
        self.assertEqual(marker.read_bytes(), b"unchanged")

    def test_unsupported_existing_yaml_name_is_diagnosable(self):
        agents = self.project / ".claude" / "agents"
        agents.mkdir(parents=True)
        existing = agents / "complex.md"
        existing.write_text("---\nname: >-\n  notes\n---\n", encoding="utf-8")
        result = self.command("claude", [role("notes")], apply=True, expected=1)
        self.assertIn("无法可靠读取 YAML 头的 name", result.stderr)
        self.assertIn(existing.name, result.stderr)
        self.assertEqual(list(agents.iterdir()), [existing])


if __name__ == "__main__":
    unittest.main(verbosity=2)
