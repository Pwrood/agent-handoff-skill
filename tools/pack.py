"""Build or check the shareable archive. Nothing is collected from the working directory."""

import argparse
import hashlib
import io
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "project-agent-handoff"
SOURCE = ROOT / "skills" / NAME
OUT = ROOT / "downloads" / f"{NAME}.zip"
CHECKSUM = OUT.with_suffix(".zip.sha256")
FILES = (
    "SKILL.md", "agents/openai.yaml",
    "references/adapter.md", "references/bridge.md", "references/environment.md",
    "references/examples.md", "references/gaps.md", "references/manual.md",
    "references/platforms.md", "references/setup.md",
    "scripts/clients.py", "scripts/configure_roles.py", "scripts/discover.py", "scripts/handoff.py",
    "scripts/path_safety.py",
)
SENSITIVE = re.compile(
    r"(?i)(?:[a-z]:[\\/](?:users|projects|项目)[\\/]|/(?:home|users)/[^/\s]+/|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk-)[\w-]{20,}|"
    r"bearer\s+[A-Za-z0-9._-]{20,}|[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12})"
)


def contents():
    start = "START_先看这里.txt"
    paths = {start: ROOT / start, f"{NAME}/LICENSE": ROOT / "LICENSE"}
    paths.update({f"{NAME}/{rel}": SOURCE / rel for rel in FILES})
    result = {}
    for name, path in paths.items():
        if not path.is_file() or path.resolve() != path:
            raise SystemExit(f"Missing file or link not allowed: {name}")
        text = path.read_text(encoding="utf-8")
        if not text.strip() or SENSITIVE.search(text):
            raise SystemExit(f"Empty or potentially sensitive content: {name}")
        result[name] = text.encode()
    return result


def validate(blob, expected):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        if z.namelist() != list(expected) or z.testzip() is not None:
            raise SystemExit("ZIP file list or CRC mismatch")
        for name, data in expected.items():
            if z.read(name) != data:
                raise SystemExit(f"Out of date: {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify without writing")
    args = parser.parse_args()
    expected = contents()
    if args.check:
        blob = OUT.read_bytes()
    else:
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as z:
            for name, data in expected.items():
                info = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        blob = stream.getvalue()
    validate(blob, expected)
    digest = f"{hashlib.sha256(blob).hexdigest()}  {OUT.name}\n"
    if args.check:
        if CHECKSUM.read_text(encoding="ascii") != digest:
            raise SystemExit("SHA-256 mismatch")
    else:
        OUT.parent.mkdir(exist_ok=True)
        OUT.write_bytes(blob)
        CHECKSUM.write_text(digest, encoding="ascii", newline="\n")
    print(f"{len(expected)} files, {len(blob)} bytes. {digest.strip()}")


if __name__ == "__main__":
    main()
