---
description: Plan and execute project tasks through the portable factory with deterministic quality gates.
---

Read .factory/README.md and .factory/config.json.
Use the configured harness and model instead of a hard-coded provider.
Run `python .factory/factory.py doctor` before execution.
If the doctor fails, resolve the reported prerequisite before a delivery run.
Define the goal, path scopes, dependencies, and acceptance criteria.
Create a task plan under .factory/plans/.
Run `python .factory/factory.py plan --tasks .factory/plans/tasks.json`.
Run `python .factory/factory.py run --tasks .factory/plans/tasks.json`.
Do not replace failed gates with prose or an agent verdict.
Do not invoke Squad or another team inside a factory worker.
Report the candidate branch and execution records.
Leave merge, push, and deployment to the user.
