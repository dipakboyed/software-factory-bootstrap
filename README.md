# Portable Software Factory Bootstrap

A reusable delivery core for agent-assisted software work.
The application stack, AI harness, model, and cloud remain configurable.
The core requires Python 3.11+ and Git.
It has no package dependencies or mandatory hosted service.

**[Research and architecture decision](docs/research.md)** covers the supplied article, talk, Swarm, Agents SDK, and other options.

## Install into a project

Run these commands from this bootstrap directory:

```powershell
python bootstrap.py --target C:\path\to\project --stack python --harness copilot --copilot-agent
```

For .NET, select `--stack dotnet`.
For another stack, select `--stack generic`.
For another harness, select `--harness custom`.
For an Agency-managed Copilot account, select `--harness agency-copilot`.
For an optional GitHub CI template, add `--github-actions`.
Adapt that workflow's SDK and service setup to the application.
The installer never edits application code.
It preserves existing factory configuration and refuses to overwrite modified factory assets.
The installed `.factory/` directory works without this source repository.

## Configure the project

1. Define project commands in `.factory/config.json`.
2. Define protected acceptance checks.
3. Configure the harness command and optional model arguments.
4. Authenticate the harness.
5. Commit the initial project and factory files.
6. Run `python .factory/factory.py doctor` from the project root.

Build, test, and acceptance gates are required by default.
The core always requires test and acceptance gates.
The generic preset leaves commands empty rather than a false successful placeholder.
The Python preset expects `src/`, `tests/`, and `acceptance/`.
The .NET preset expects a VSTest-compatible solution and an xUnit `Category=Acceptance` trait.
Its TRX guard rejects zero selected tests and incomplete success.
Other frameworks can use different filters and result formats.
Project-specific commands can replace every preset command.

## Create and execute a plan

Run these commands from the target project:

```powershell
python .factory/factory.py plan --goal "Add the exact feature and acceptance criteria here"
python .factory/factory.py plan --tasks .factory/plans/tasks.json
python .factory/factory.py run --tasks .factory/plans/tasks.json
python .factory/factory.py status
```

Review the generated plan before `run`.

The factory provides six roles:

- Architect.
- Developer.
- Tester.
- Reviewer.
- Operator.
- Documenter.

Only the roles that a task needs execute.
A separate final reviewer always executes.
Independent tasks run concurrently in separate worktrees.
Explicit dependencies define the task order.
The controller runs executable gates before and after integration.
Task gates cover build, lint, and unit tests.
The integrated candidate must also pass the full acceptance contract.
It publishes a local `factory/RUN_ID` branch only after success.
The source checkout stays unchanged.
No automatic push, merge, or PR occurs.

## Select another model or harness

Set `harness.model` and `harness.model_args` for the chosen CLI.
An empty model keeps the harness default.

This example uses standard input instead of a Copilot-specific prompt argument:

```json
{
  "input": "stdin",
  "command": ["your-agent-wrapper"],
  "model": null,
  "model_args": [],
  "env": {}
}
```

The wrapper must run the agent and satisfy the [adapter contract](templates/PROJECT.md#adapter-contract).
A successful response ends with:

```text
FACTORY_RESULT {"status":"complete","summary":"result"}
```

The core does not import a model SDK.
An adapter can use a commercial API, an existing harness, or a local model.
Actual tool use and model quality depend on that adapter.
The standalone Copilot preset passes task text through standard input.
The Agency preset passes task text as an argument because the wrapper does not forward standard input.

## Optional container runner

The default runner executes harness commands on the host.
To run each planner, worker, and reviewer in a fresh Docker container, set `runner` in `.factory/config.json`:

```json
{
  "type": "container",
  "image": "your-agent-image:tag",
  "network": "none",
  "env": [],
  "user": "1000:1000"
}
```

Install Docker and prepare the image on the host before execution.
The image must contain the configured harness and its dependencies.
The harness command and its paths must work inside the image.
The runner does not pull images automatically.
For a remote model, explicitly select `"network": "bridge"` and list required credential names in `env`.
The container receives only those host variables and the harness's configured environment.
Use short-lived, limited credentials.
The container sees a disposable checkout, not the host repository or Docker socket.
The controller copies successful edits back and applies the usual path audits.
It rejects checkouts with symbolic links or special files in container mode.
It runs as a non-root user with a read-only root filesystem and a writable temporary directory.
The default UID and GID match the host on Unix and are `1000:1000` on Windows.
Set `user` to a non-root numeric UID:GID if the image or checkout needs another identity.

**Boundary:** setup, build, test, acceptance, deployment, and smoke commands still run on the host.
The image and the Docker daemon remain trusted.
Network access is unrestricted when `bridge` is enabled.
Use a stronger external isolation boundary for untrusted code or sensitive environments.

## Optional Copilot and Squad interfaces

The optional Copilot agent provides a project entry point:

```powershell
copilot --agent factory
```

Squad is optional.
The researched Squad release requires Node.js 22.5+:

```powershell
npm install --global @bradygaster/squad-cli@2.0.0
```

Run these commands from a target project:

```powershell
squad init --client copilot
copilot --agent squad
```

Give Squad the goal and `.factory/README.md` as the execution contract.
Use Squad as an outer coordinator, or use this factory's workers.
Do not nest a complete Squad team inside every factory worker.
Squad installation can add its own project files.
The bootstrap does not run it automatically.
The [Squad repository](https://github.com/github/squad) documents other supported clients.

## Deployment

Adapt `presets/azure.example.json` or define commands for another cloud.
The Azure example expects project-owned Bicep, a revision-specific artifact, and a health script.
It is not a deployable application template.

Run these commands after a review of the chosen source revision:

```powershell
python .factory/factory.py verify
python .factory/factory.py deploy --verification RUN_ID --approve
```

The configuration must already contain deploy and smoke commands.
The verified revision and policy must match the current project exactly.
Any policy edit requires new verification.
A failed smoke command records a failed deployment.
The core never substitutes a model's approval for the command results.

Release a previous verified revision through the configured rollback command:

```powershell
python .factory/factory.py rollback --verification PREVIOUS_RUN_ID --approve
```

The previous proof must match the current factory policy.
Rollback also requires a successful smoke check.

## Verify the bootstrap

Run the offline contract:

```powershell
python -m unittest discover -s tests -p test_factory.py -v
```

Run the opt-in live Copilot contract:

```powershell
$env:FACTORY_LIVE_COPILOT = "1"
python -m unittest discover -s tests -p test_factory.py -k LiveCopilotTests -v
Remove-Item Env:\FACTORY_LIVE_COPILOT
```

The live contract uses two separate harness calls.
Set `FACTORY_LIVE_COPILOT_MODEL` to test a specific model.
If the variable is unset, the contract uses the default Copilot model.
It limits each call to 180 seconds.
The harness account controls model access and billed usage.
The test does not enforce a dollar or token quota.
The test needs an authenticated Copilot CLI with the necessary entitlement.
For Agency, set `FACTORY_LIVE_COPILOT_ADAPTER` to `agency-copilot` before the live contract.
If the project requires VS Code attribution, set `FACTORY_LIVE_OPEN_VSCODE` to `1`.
This opens each developer checkout before the model call.
The Agency preset assigns a fresh session identifier to each worker.
It does not reuse the caller's active session.

The offline contract uses one small feature fixture in fresh repositories.
It covers both adapter transports, task integration, retries, timeouts, path audits, failed gates, and deployment provenance.
The optional weekly CI lane uses the same live contract.
The live lane stays off until the repository variable `FACTORY_LIVE_SMOKE` equals `true`.
It requires the `COPILOT_GITHUB_TOKEN` secret and an appropriate Copilot entitlement.
Use a supported token with the `Copilot Requests` permission.
The optional `TEAMS_WORKFLOW_WEBHOOK` secret enables failure notifications through Teams Workflows.
One weekly schedule runs one live fixture, not a second test suite.

## Execution boundary

Worktrees separate task files, not host permissions.
Run untrusted code inside a suitable container or separate machine.
Local harnesses inherit the host environment.
Local records can contain source excerpts and tool output.
The installed ignore file excludes those records from Git.
The factory does not upload telemetry.

Interrupted runs retain records but require a new run.
The core does not claim compatibility with every harness or a complete autonomous production system.

## Harness setup notes

The standard Copilot preset uses the `copilot` executable on `PATH`.
An Agency session does not prove that the standalone executable has the same model access.
For an Agency-managed account, use the separate `agency-copilot` preset.
That preset keeps the caller's model selection policy but requests a fresh worker session.

The doctor verifies local prerequisites, not remote authentication or model access.
The live contract verifies the actual agent boundary.
An unsupported CLI option, unavailable model, or rejected result causes a failure.
The controller does not silently substitute another model or bypass a permission decision.
