# Project factory

This directory contains a portable delivery core, role prompts, and project configuration.
The core requires Python 3.11+ and Git.
The project itself can use any stack.
The configured harness selects the model and its provider.

## Initial setup

1. Adapt `config.json` to the project.
2. Define executable build, test, and acceptance commands.
3. Keep independent acceptance checks under `acceptance/` or another protected path.
4. Keep `.factory/` and CI policy files outside task write paths.
5. Add generated project artifacts to the project `.gitignore`.
6. Commit the initial project and factory files.
7. Authenticate the selected harness.
8. Run `python .factory/factory.py doctor`.

The Python preset expects `src/`, `tests/`, and `acceptance/`.
Its test command rejects zero discovered tests.
The .NET preset expects a VSTest-compatible solution and an xUnit `Category=Acceptance` trait.
Its TRX result guard rejects zero selected tests and incomplete success.
Other test frameworks can use different filters and result formats.
No preset guesses an existing project's commands.

## Plan and execute

1. Run `python .factory/factory.py plan --goal "YOUR EXACT GOAL"`.
2. Review `.factory/plans/tasks.json`.
3. Run `python .factory/factory.py plan --tasks .factory/plans/tasks.json`.
4. Run `python .factory/factory.py run --tasks .factory/plans/tasks.json`.
5. Inspect the returned candidate branch and `.factory/runs/`.

The core runs independent tasks concurrently.
Each task receives a separate Git worktree.
The controller owns commits and integrates task results.
Each task passes build, lint, and unit-test commands.
The integrated candidate must also pass the full acceptance commands.
A separate reviewer process must pass before the controller publishes a local candidate branch.
The core does not merge or push that branch.
Task retries start from a fresh worktree and include failure evidence.
An interrupted run keeps its records but does not support in-place resume.
A new run starts from the current committed source.

## Container runner

Set `runner` in `config.json` to opt in:

```json
{"type":"container","image":"your-agent-image:tag","network":"none","env":[],"user":"1000:1000"}
```

Prepare the Docker image locally with the configured harness and its dependencies.
The harness command must use paths that exist in the image.
Each planner, worker, and reviewer call receives a fresh disposable checkout.
The runner uses a non-root user, a read-only root filesystem, and no network by default.
Set `network` to `bridge` and list the required host environment variable names in `env` for a remote model.
Pass only short-lived credentials with limited permissions.
The runner rejects symbolic links and special files in container checkouts.
The controller audits all copied changes against the task paths.

Project setup, build, test, acceptance, deployment, and smoke commands still run on the host.
The Docker daemon and image are trusted.
Container mode does not guarantee isolation from a malicious kernel or an unrestricted network.

## Verify and deploy

1. Review the candidate branch.
2. Switch to the approved source revision.
3. Run `python .factory/factory.py verify`.
4. Configure the project's deploy and smoke commands.
5. If configuration changes, run `verify` again.
6. Run `python .factory/factory.py deploy --verification RUN_ID --approve`.

Deployment requires the exact verified commit, an unchanged factory policy, and a clean repository.
The command exports `FACTORY_VERIFIED_SHA` for revision-specific deployment.
A failed smoke check produces a failed deployment record.
The core does not attempt an automatic rollback.
An explicit rollback can release an older verified revision:

```powershell
python .factory/factory.py rollback --verification PREVIOUS_RUN_ID --approve
```

The previous proof must match the current factory policy.
The rollback command exports both `FACTORY_VERIFIED_SHA` and `PREVIOUS_VERIFIED_SHA`.
The rollback does not change the local source revision.

## Adapter contract

Each command is an argument array, not a shell string.
The harness receives the prompt through an argument, a prompt file, or standard input.
General placeholders are `{python}`, `{repo}`, `{prompt}`, `{prompt_file}`, `{model}`, and `{env:NAME}`.
Harness commands also support `{session_id}` and `{log_dir}`.
Each harness call receives a new session identifier and a distinct log directory.
The harness must return a zero exit code and this final output line:

```text
FACTORY_RESULT {"status":"complete","summary":"result"}
```

Reviewer results also require `"verdict":"pass"`.
A planner result includes `"plan":{"tasks":[...]}`.
The environment includes `FACTORY_ROLE` and `FACTORY_TASK_ID`.
Optional `harness.model_args` append the selected model to the command.
An empty model leaves the harness default unchanged.
An adapter can wrap any harness or direct model API that satisfies this contract.
The contract does not establish compatibility with every product or model.

## Execution boundary

Git worktrees prevent ordinary file conflicts.
They are not security sandboxes.
Host processes retain host permissions and inherited environment variables.
Use an external isolation boundary for untrusted repositories or unattended project commands.
The Copilot preset permits file edits and selected Git reads, not arbitrary shell commands.
Project gates run outside the model through the controller.
An unavailable tool or credential causes failure instead of an automatic permission bypass.
Local records can contain source excerpts and tool output.
Keep them private and outside version control.
