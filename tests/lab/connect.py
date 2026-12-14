"""Local connection for the fictional desk used by this offline acceptance test."""
import json
from pathlib import Path
import subprocess
import sys

request = json.loads(sys.stdin.buffer.read())
program = [sys.executable, "-I", "-B", str(Path(__file__).with_name("desk.py"))]
args = ["--lodge", request["role"]["route"], "--engine", request["role"]["model"]]
if request["session"]:
    args += ["--lane", request["session"]]
created = json.loads(subprocess.check_output(program + args, input=request["prompt"].encode(), timeout=10))
if created["phase"] != "queued":
    sys.exit(2)
result = json.loads(subprocess.check_output(program + ["--collect", created["number"]], timeout=10))
if result["job"] != created["number"] or result["phase"] != "sealed":
    sys.exit(3)
print(json.dumps({"id":request["id"],"session":result["lane"],"state":"completed",
                  "kind":"original","answer":result["final_message"]}))
