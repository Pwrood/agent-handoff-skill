"""Offline fictional workbench. Deterministic test data. No LLM or real host."""
import argparse
import json
from pathlib import Path
import secrets
import sys

def emit(data):
    print(json.dumps(data))

p = argparse.ArgumentParser()
action = p.add_mutually_exclusive_group(required=True)
action.add_argument("--lodge", metavar="ALIAS", help="dispatch a prompt over stdin to a named worker")
action.add_argument("--collect", metavar="JOB", help="read the final output of a submitted job")
p.add_argument("--lane", help="continue the supplied conversation ref")
p.add_argument("--engine", help="select model id")
a = p.parse_args()
if a.lodge:
    if a.engine != "test-only" or a.lodge != "typesetter":
        sys.exit(2)
    key = "job-" + secrets.token_hex(4)
    lane = a.lane or ("lane-" + secrets.token_hex(4))
    thread = Path(lane + ".txt")
    text = sys.stdin.buffer.read().decode()
    if a.lane:
        assert "S-41" not in text and thread.is_file()
        reply = thread.read_text(encoding="utf8") + "｜第二版\n"
    else:
        assert "S-41" in text
        thread.write_text("S-41",encoding="utf8")
        reply = "S-41｜第一版\n"
    Path(key+".data").write_text(json.dumps(dict(job=key, phase="sealed",lane=lane,
                                brief="摘要不等于原文", final_message=reply)),encoding="utf8")
    emit({"phase":"queued","number":key})
else:
    emit(json.loads(Path(a.collect+".data").read_text(encoding="utf8")))
