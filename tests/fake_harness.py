"""Deterministic executable fixture for the actual harness boundary."""

import json
import os
from pathlib import Path
import sys
import time


if "--stdin" in sys.argv:
    prompt = sys.stdin.read()
else:
    prompt = Path(sys.argv[1]).read_text(encoding="utf-8")
if not prompt:
    sys.exit(5)

role = os.environ["FACTORY_ROLE"]
task_id = os.environ["FACTORY_TASK_ID"]
behavior = os.environ.get("FAKE_BEHAVIOR", "success")
result = {"status": "complete", "summary": task_id}

if behavior == "timeout":
    time.sleep(20)
elif behavior == "missing-marker":
    print("Everything is fine.")
    sys.exit(0)
elif behavior == "blocked":
    result["status"] = "blocked"
elif task_id == "plan":
    result["plan"] = {"tasks": [{
        "id": "feature", "role": "developer", "objective": "Set VALUE to 42.",
        "paths": ["src/*"], "depends_on": [], "acceptance": ["VALUE equals 42."],
    }]}
elif role == "reviewer":
    result["verdict"] = "fail" if behavior == "reject-review" else "pass"
    if behavior == "review-edit":
        Path("src/feature.py").write_text("VALUE = 99\n", encoding="utf-8")
elif behavior == "protected":
    Path("acceptance/test_contract.py").write_text("# weakened\n", encoding="utf-8")
elif behavior == "outside-scope":
    Path("README.md").write_text("unrequested\n", encoding="utf-8")
elif task_id == "feature":
    value = -1 if behavior == "bad-code" else 13 if behavior == "bad-acceptance" else 42
    if behavior == "retry":
        counter = Path(os.environ["FAKE_COUNTER"])
        if not counter.exists():
            counter.write_text("first failure", encoding="utf-8")
            value = -1
        elif "Previous attempt failed" not in prompt:
            sys.exit(7)
    Path("src/feature.py").write_text(f"VALUE = {value}\n", encoding="utf-8")
elif task_id == "partial":
    Path("src/feature.py").write_text("VALUE = 13\n", encoding="utf-8")
elif task_id in ("alpha", "beta"):
    time.sleep(0.1)
    Path(f"src/{task_id}.py").write_text(f"NAME = '{task_id}'\n", encoding="utf-8")

print("FACTORY_RESULT " + json.dumps(result))
