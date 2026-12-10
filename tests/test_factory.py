import copy
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import bootstrap
import factory


ROOT = Path(__file__).resolve().parents[1]
FAKE = Path(__file__).with_name("fake_harness.py")


def task(name="feature", paths=None, depends=None):
    return {
        "id": name, "role": "developer", "objective": "Set VALUE to 42.",
        "paths": ["src/*"] if paths is None else paths,
        "depends_on": [] if depends is None else depends,
        "acceptance": ["VALUE equals 42."],
    }


class Fixture(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(
            prefix="factory-contract-",
            ignore_cleanup_errors=isinstance(self, LiveCopilotTests) and os.name == "nt",
        )
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name)
        self.repo = self.home / "project with spaces"
        self.repo.mkdir()
        bootstrap.install(self.repo, "python", "custom", True)
        (self.repo / "src").mkdir()
        (self.repo / "src" / "__init__.py").write_text("", encoding="utf-8")
        (self.repo / "tests").mkdir()
        (self.repo / "acceptance").mkdir()
        (self.repo / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
        (self.repo / "README.md").write_text("Contract fixture\n", encoding="utf-8")
        (self.repo / "src" / "feature.py").write_text("VALUE = 0\n", encoding="utf-8")
        (self.repo / "tests" / "test_unit.py").write_text(
            "import unittest\nfrom src.feature import VALUE\n"
            "class Unit(unittest.TestCase):\n"
            "    def test_nonnegative(self): self.assertGreaterEqual(VALUE, 0)\n", encoding="utf-8",
        )
        (self.repo / "acceptance" / "test_contract.py").write_text(
            "import unittest\nfrom src.feature import VALUE\n"
            "class Contract(unittest.TestCase):\n"
            "    def test_exact_value(self): self.assertEqual(VALUE, 42)\n", encoding="utf-8",
        )
        self.config = json.loads((self.repo / ".factory" / "config.json").read_text())
        self.config["harness"] = {
            "input": "argv", "command": ["{python}", str(FAKE), "{prompt_file}"],
            "model": None, "model_args": [], "env": {},
        }
        self.config["limits"]["attempts"] = 1
        self.config["limits"]["harness_timeout_seconds"] = 10
        self.save_config()
        factory.git(self.repo, "init", "--quiet")
        self.commit()

    def save_config(self):
        factory.write_json(self.repo / ".factory" / "config.json", self.config)

    def commit(self):
        factory.git(self.repo, "add", "--all")
        factory.git(
            self.repo, "-c", "user.name=Contract Fixture", "-c", "user.email=fixture@localhost",
            "commit", "--quiet", "-m", "fixture",
        )

    def behavior(self, name):
        self.config["harness"]["env"]["FAKE_BEHAVIOR"] = name
        self.save_config()
        self.commit()

    def latest(self):
        states = [factory.read_json(p) for p in (self.repo / ".factory" / "runs").glob("*/state.json")]
        return max(states, key=lambda state: state["started_at"])

    def assert_no_branch(self):
        self.assertEqual(factory.git(self.repo, "branch", "--list", "factory/*"), "")
        factory.clean(self.repo)


class InstallerTests(Fixture):
    def test_bootstrap_cli_installs_a_portable_factory(self):
        target = self.home / "new-project"
        target.mkdir()
        command = [
            sys.executable, str(ROOT / "bootstrap.py"), "--target", str(target),
            "--stack", "python", "--harness", "custom", "--copilot-agent",
        ]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((target / ".factory" / "factory.py").is_file())
        self.assertTrue((target / ".github" / "agents" / "factory.agent.md").is_file())
        config = factory.config_for(target)
        self.assertEqual(config["required_gates"], ["build", "test", "acceptance"])
        self.assertEqual(config["harness"]["input"], "stdin")

    def test_install_is_repeatable_and_keeps_configuration(self):
        config_before = (self.repo / ".factory" / "config.json").read_bytes()
        bootstrap.install(self.repo, "dotnet", "copilot", True)
        bootstrap.install(self.repo, "python", "custom", True)
        self.assertEqual((self.repo / ".factory" / "config.json").read_bytes(), config_before)
        factory.clean(self.repo)

    def test_modified_owned_file_blocks_entire_update(self):
        role = self.repo / ".factory" / "roles" / "developer.md"
        role.write_text("Project-specific role\n", encoding="utf-8")
        before = (self.repo / ".factory" / "factory.py").read_bytes()
        with self.assertRaisesRegex(ValueError, "Refuse to overwrite"):
            bootstrap.install(self.repo)
        self.assertEqual(role.read_text(), "Project-specific role\n")
        self.assertEqual((self.repo / ".factory" / "factory.py").read_bytes(), before)

    def test_unowned_agent_file_is_not_overwritten(self):
        agent = self.repo / ".github" / "agents" / "factory.agent.md"
        agent.write_text("Existing agent\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            bootstrap.install(self.repo, copilot_agent=True)
        self.assertEqual(agent.read_text(), "Existing agent\n")


class PlanAndConfigTests(Fixture):
    def test_doctor_rejects_missing_acceptance_and_dirty_source(self):
        self.config["commands"]["acceptance"] = []
        with self.assertRaisesRegex(factory.FactoryError, "commands.acceptance"):
            factory.doctor(self.repo, self.config)
        self.config["commands"]["acceptance"] = [["{python}", "-V"]]
        self.config["commands"]["build"] = []
        with self.assertRaisesRegex(factory.FactoryError, "commands.build"):
            factory.doctor(self.repo, self.config)
        self.config["commands"]["build"] = [["{python}", "-V"]]
        (self.repo / "README.md").write_text("dirty", encoding="utf-8")
        with self.assertRaisesRegex(factory.FactoryError, "clean"):
            factory.doctor(self.repo, self.config)

    def test_plan_rejects_cycles_unknown_dependencies_and_path_escape(self):
        for tasks in (
            [task(depends=["unknown"])],
            [task(depends=["feature"])],
            [task(paths=["../outside"])],
            [task(), task()],
        ):
            with self.subTest(tasks=tasks), self.assertRaises(factory.FactoryError):
                factory.tasks_for({"tasks": tasks})

    def test_goal_creates_valid_plan_without_source_changes(self):
        output = self.repo / ".factory" / "plans" / "new.json"
        result = factory.plan_factory(self.repo, self.config, "Set VALUE to 42.", output)
        self.assertEqual(result["tasks"][0]["id"], "feature")
        self.assertEqual(factory.read_json(output), result)
        factory.clean(self.repo)
        with self.assertRaisesRegex(factory.FactoryError, "exists"):
            factory.plan_factory(self.repo, self.config, "Do not replace", output)
        with self.assertRaisesRegex(factory.FactoryError, "inside"):
            factory.plan_factory(self.repo, self.config, "Outside path", self.home / "outside.json")

    def test_placeholders_pass_literal_arguments_and_require_environment(self):
        context = {"prompt": "Do not expand {env:SECRET}", "repo": "a path with spaces"}
        self.assertEqual(factory.expand("{prompt}", context), context["prompt"])
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(factory.FactoryError, "absent"):
            factory.expand("{env:NOT_SET}", {})

    def test_zero_discovered_tests_fail(self):
        empty = self.home / "empty_tests"
        empty.mkdir()
        with patch.object(sys, "path", sys.path.copy()), \
                patch.object(unittest, "defaultTestLoader", unittest.TestLoader()) as loader:
            loader.discover(str(self.repo))
            with self.assertRaisesRegex(factory.FactoryError, "zero"):
                factory.python_test(str(empty))

    def test_dotnet_results_reject_zero_and_failed_tests(self):
        for total, passed in ((0, 0), (2, 1), (2, 2)):
            with self.subTest(total=total, passed=passed):
                (self.home / "results.trx").write_text(
                    f'<TestRun xmlns="urn:trx"><ResultSummary><Counters total="{total}" passed="{passed}"/>'
                    '</ResultSummary></TestRun>', encoding="utf-8",
                )
                if total and total == passed:
                    self.assertEqual(factory.trx_results(self.home), total)
                else:
                    with self.assertRaises(factory.FactoryError):
                        factory.trx_results(self.home)

    def test_output_must_end_with_the_result_marker(self):
        with self.assertRaises(factory.FactoryError):
            factory.marker('FACTORY_RESULT {"status":"complete"}\nlater unstructured failure')

    def test_adapter_diagnostics_do_not_corrupt_standard_output(self):
        output = factory.execute(
            [sys.executable, "-c", "import sys;print('FACTORY_RESULT {}');print('diagnostic',file=sys.stderr)"],
            self.repo, self.home / "diagnostic.log", 10,
        )
        self.assertEqual(factory.marker(output), {})
        self.assertIn("diagnostic", (self.home / "diagnostic.stderr.log").read_text())

    def test_stdin_contract_and_model_arguments(self):
        self.config["harness"]["input"] = "stdin"
        self.config["harness"]["command"] = ["{python}", str(FAKE), "--stdin"]
        self.config["harness"]["model"] = "project-selected-model"
        self.config["harness"]["model_args"] = ["--model", "{model}"]
        evidence = self.home / "stdin-evidence"
        result = factory.invoke(self.repo, self.config, "Read only.", evidence, "architect", "stdin")
        self.assertEqual(result["status"], "complete")
        record = factory.read_json(evidence / "harness.json")
        self.assertIn("{model}", record["command_template"])


class ExecutionTests(Fixture):
    def test_worktree_registration_is_serialized(self):
        state = {"active": 0, "max": 0}
        guard = threading.Lock()

        def fake_git(*args):
            with guard:
                state["active"] += 1
                state["max"] = max(state["max"], state["active"])
            time.sleep(0.1)
            with guard:
                state["active"] -= 1

        with patch.object(factory, "git", side_effect=fake_git):
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(factory.worktree, self.repo, self.home / str(i), "HEAD")
                           for i in range(2)]
                for future in futures:
                    future.result()
        self.assertEqual(state["max"], 1)

    def test_worktree_cleanup_retries_transient_windows_delete_failure(self):
        error = factory.FactoryError("git worktree failed: error: failed to delete: Permission denied")
        with patch.object(factory.os, "name", "nt"), \
                patch.object(factory, "git", side_effect=error) as git, \
                patch.object(type(self.home), "rmdir", side_effect=[PermissionError(), None]) as rmdir, \
                patch.object(factory.time, "sleep"):
            factory.remove_worktree(self.repo, self.home)
        self.assertEqual(git.call_count, 1)
        self.assertEqual(rmdir.call_count, 2)

    def test_worktree_cleanup_accepts_only_empty_unregistered_directory(self):
        error = factory.FactoryError("git worktree failed: error: failed to delete: Permission denied")
        path = self.home / "locked"
        path.mkdir()
        with patch.object(factory.os, "name", "nt"), \
                patch.object(factory, "git", side_effect=[error, "worktree elsewhere"]), \
                patch.object(type(path), "rmdir", side_effect=PermissionError), \
                patch.object(factory.time, "sleep"), patch("builtins.print"):
            factory.remove_worktree(self.repo, path)
        (path / "retained.txt").touch()
        with patch.object(factory.os, "name", "nt"), \
                patch.object(factory, "git", side_effect=error), \
                patch.object(type(path), "rmdir", side_effect=PermissionError), \
                patch.object(factory.time, "sleep"), self.assertRaises(factory.FactoryError):
            factory.remove_worktree(self.repo, path)

    def test_stdin_delivery_uses_the_same_factory_contract(self):
        self.config["harness"]["input"] = "stdin"
        self.config["harness"]["command"] = ["{python}", str(FAKE), "--stdin"]
        self.save_config()
        self.commit()
        result = factory.run_factory(self.repo, self.config, [task()])
        self.assertEqual(result["status"], "succeeded")
        self.assertEqual(factory.git(self.repo, "show", f"{result['branch']}:src/feature.py"), "VALUE = 42")

    def test_delivery_creates_verified_candidate_without_source_edits(self):
        original = factory.git(self.repo, "rev-parse", "HEAD")
        result = factory.run_factory(self.repo, self.config, [task()])
        self.assertEqual(result["status"], "succeeded")
        self.assertEqual(result["review"]["verdict"], "pass")
        self.assertEqual(factory.git(self.repo, "show", f"{result['branch']}:src/feature.py"), "VALUE = 42")
        self.assertEqual(result["gates"]["acceptance"]["status"], "passed")
        self.assertEqual(factory.git(self.repo, "rev-parse", "HEAD"), original)
        self.assertEqual((self.repo / "src" / "feature.py").read_text(), "VALUE = 0\n")
        factory.clean(self.repo)

    def test_failure_contract_blocks_candidate_publication(self):
        for behavior in ("bad-code", "bad-acceptance", "protected", "outside-scope", "missing-marker", "blocked",
                         "reject-review", "review-edit"):
            with self.subTest(behavior=behavior):
                self.behavior(behavior)
                with self.assertRaises(factory.FactoryError):
                    factory.run_factory(self.repo, self.config, [task()])
                self.assertEqual(self.latest()["status"], "failed")
                self.assert_no_branch()

    def test_partial_tasks_require_full_acceptance_only_after_integration(self):
        partial = {**task("partial"), "objective": "Prepare a positive intermediate value.",
                   "acceptance": ["The intermediate source passes its unit contract."]}
        result = factory.run_factory(self.repo, self.config, [partial, task(depends=["partial"])])
        self.assertEqual(result["status"], "succeeded")
        self.assertEqual(result["gates"]["acceptance"]["status"], "passed")
        self.assertEqual(result["tasks"]["partial"]["gates"]["acceptance"]["status"],
                         "deferred_to_integration")

    def test_retry_uses_fresh_workspace_and_failure_feedback(self):
        self.config["limits"]["attempts"] = 2
        self.config["harness"]["env"] = {
            "FAKE_BEHAVIOR": "retry", "FAKE_COUNTER": str(self.home / "retry-counter"),
        }
        self.save_config()
        self.commit()
        result = factory.run_factory(self.repo, self.config, [task()])
        self.assertEqual(result["tasks"]["feature"]["attempts"], 2)
        run = self.repo / ".factory" / "runs" / result["id"]
        self.assertTrue((run / "tasks" / "feature" / "1" / "failure.json").is_file())
        self.assertTrue((run / "tasks" / "feature" / "1" / "changes.patch").is_file())

    def test_parallel_tasks_and_dependency_integrate(self):
        (self.repo / "src" / "feature.py").write_text("VALUE = 42\n", encoding="utf-8")
        self.commit()
        tasks = [task("alpha", ["src/alpha.py"]), task("beta", ["src/beta.py"]),
                 {**task("dependent", [], ["alpha", "beta"]), "role": "architect"}]
        result = factory.run_factory(self.repo, self.config, tasks)
        self.assertEqual(set(result["tasks"]), {"alpha", "beta", "dependent"})
        for name in ("alpha", "beta"):
            self.assertIn(name, factory.git(self.repo, "show", f"{result['branch']}:src/{name}.py"))
        records = self.repo / ".factory" / "runs" / result["id"] / "tasks"
        for name in ("alpha", "beta"):
            self.assertTrue((records / name / "1" / "gates.json").is_file())

    def test_timeout_and_process_exit_fail(self):
        self.config["limits"]["harness_timeout_seconds"] = 1
        self.behavior("timeout")
        with self.assertRaisesRegex(factory.FactoryError, "timeout"):
            factory.run_factory(self.repo, self.config, [task()])
        self.assert_no_branch()
        with self.assertRaisesRegex(factory.FactoryError, "exited with 9"):
            factory.execute([sys.executable, "-c", "raise SystemExit(9)"], self.repo,
                            self.home / "failure.log", 10)

    def test_lock_blocks_competing_operations(self):
        with factory.locked(self.repo), self.assertRaisesRegex(factory.FactoryError, "holds"):
            factory.run_factory(self.repo, self.config, [task()])
        self.assertFalse((self.repo / ".factory" / "run.lock").exists())

    def test_cli_validates_plan_and_returns_nonzero_on_error(self):
        path = self.repo / ".factory" / "plans" / "tasks.json"
        factory.write_json(path, {"tasks": [task()]})
        command = [sys.executable, str(self.repo / ".factory" / "factory.py")]
        good = subprocess.run(command + ["plan", "--tasks", str(path)], cwd=self.repo, capture_output=True)
        self.assertEqual(good.returncode, 0, good.stderr.decode())
        bad = subprocess.run(command + ["run", "--tasks", "absent.json"], cwd=self.repo, capture_output=True)
        self.assertNotEqual(bad.returncode, 0)


class DeploymentTests(Fixture):
    def configure_release(self):
        (self.repo / "src" / "feature.py").write_text("VALUE = 42\n", encoding="utf-8")
        self.release_marker = self.home / "deployed-sha"
        self.config["commands"]["deploy"] = [[
            "{python}", "-c",
            "import os,pathlib;pathlib.Path(os.environ['TEST_RELEASE_MARKER']).write_text(os.environ['FACTORY_VERIFIED_SHA'])",
        ]]
        self.config["commands"]["smoke"] = [["{python}", "-c", "print('healthy')"]]
        self.save_config()
        self.commit()

    def test_deploy_requires_approval_and_exact_verified_revision(self):
        self.configure_release()
        proof = factory.verify(self.repo, self.config)
        with self.assertRaisesRegex(factory.FactoryError, "approve"):
            factory.deploy(self.repo, self.config, proof["id"], False)
        self.assertFalse(self.release_marker.exists())
        with patch.dict(os.environ, {"TEST_RELEASE_MARKER": str(self.release_marker)}):
            result = factory.deploy(self.repo, self.config, proof["id"], True)
        self.assertEqual(result["status"], "deployed")
        self.assertEqual(self.release_marker.read_text(), proof["verified_sha"])
        (self.repo / "README.md").write_text("new revision\n", encoding="utf-8")
        self.commit()
        with self.assertRaisesRegex(factory.FactoryError, "current commit"):
            factory.deploy(self.repo, self.config, proof["id"], True)

    def test_rollback_uses_a_previous_verified_revision(self):
        self.configure_release()
        self.config["commands"]["rollback"] = self.config["commands"]["deploy"]
        self.save_config()
        self.commit()
        proof = factory.verify(self.repo, self.config)
        (self.repo / "README.md").write_text("Later source revision\n", encoding="utf-8")
        self.commit()
        with patch.dict(os.environ, {"TEST_RELEASE_MARKER": str(self.release_marker)}):
            result = factory.deploy(self.repo, self.config, proof["id"], True, rollback=True)
        self.assertEqual(result["status"], "rolled_back")
        self.assertEqual(self.release_marker.read_text(), proof["verified_sha"])

    def test_release_revision_placeholder_uses_exported_environment(self):
        self.configure_release()
        self.config["commands"]["deploy"] = [[
            "{python}", "-c", "import pathlib,sys;pathlib.Path(sys.argv[1]).write_text(sys.argv[2])",
            str(self.release_marker), "{env:FACTORY_VERIFIED_SHA}",
        ]]
        self.save_config()
        self.commit()
        proof = factory.verify(self.repo, self.config)
        factory.deploy(self.repo, self.config, proof["id"], True)
        self.assertEqual(self.release_marker.read_text(), proof["verified_sha"])

    def test_changed_policy_and_failed_smoke_block_success(self):
        self.configure_release()
        proof = factory.verify(self.repo, self.config)
        changed = copy.deepcopy(self.config)
        changed["limits"]["workers"] = 3
        with self.assertRaisesRegex(factory.FactoryError, "factory policy"):
            factory.deploy(self.repo, changed, proof["id"], True)
        self.config["commands"]["smoke"] = [["{python}", "-c", "raise SystemExit(6)"]]
        self.save_config()
        self.commit()
        proof = factory.verify(self.repo, self.config)
        with patch.dict(os.environ, {"TEST_RELEASE_MARKER": str(self.release_marker)}):
            with self.assertRaisesRegex(factory.FactoryError, "exited with 6"):
                factory.deploy(self.repo, self.config, proof["id"], True)
        self.assertEqual(self.latest()["status"], "failed")

    def test_failed_acceptance_produces_no_verification(self):
        with self.assertRaises(factory.FactoryError):
            factory.verify(self.repo, self.config)
        self.assertEqual(self.latest()["status"], "failed")


class ContainerRunnerTests(Fixture):
    def configure_container(self):
        self.config["runner"] = {"type": "container", "image": "python:3.12-alpine"}
        self.config["harness"] = {
            "input": "argv", "command": ["python3", "-c", "pass", "{prompt_file}"],
            "model": None, "model_args": [], "env": {},
        }

    def test_runner_validates_configuration(self):
        self.configure_container()
        for field, value in (("image", "-invalid"), ("network", "host"),
                             ("env", ["BAD=VALUE"]), ("user", "root"), ("user", "000:1000")):
            config = copy.deepcopy(self.config)
            config["runner"][field] = value
            factory.write_json(self.repo / ".factory" / "config.json", config)
            with self.subTest(field=field), self.assertRaises(factory.FactoryError):
                factory.config_for(self.repo)

    def test_container_changes_are_audited_and_environment_is_explicit(self):
        self.configure_container()
        self.config["runner"]["env"] = ["ALLOWED_TOKEN"]
        evidence = self.home / "evidence"

        def fake_execute(command, cwd, evidence_path, timeout, context=None, stdin=None, extra_env=None):
            self.assertIn("--read-only", command)
            self.assertEqual(command[command.index("--network") + 1], "none")
            self.assertNotIn("SECRET_TOKEN", command)
            self.assertIn("ALLOWED_TOKEN", command)
            self.assertEqual(context["prompt_file"], "/factory-input/prompt.txt")
            mount = next(arg for arg in command if arg.startswith("type=bind,src=") and arg.endswith(",dst=/workspace"))
            checkout = Path(mount[len("type=bind,src="):-len(",dst=/workspace")])
            (checkout / "src" / "feature.py").write_text("VALUE = 42\n", encoding="utf-8")
            (checkout / "acceptance" / "test_contract.py").write_text("weakened\n", encoding="utf-8")
            return 'FACTORY_RESULT {"status":"complete","summary":"done"}'

        with patch.dict(os.environ, {"ALLOWED_TOKEN": "allowed", "SECRET_TOKEN": "private"}), \
                patch.object(factory, "execute", side_effect=fake_execute):
            factory.invoke(self.repo, self.config, "Task", evidence, "developer", "feature")
        self.assertEqual((self.repo / "src" / "feature.py").read_text(), "VALUE = 42\n")
        with self.assertRaisesRegex(factory.FactoryError, "Protected path"):
            factory.audit(self.repo, factory.git(self.repo, "rev-parse", "HEAD"), task(), self.config)

    def test_failed_result_does_not_apply_container_changes(self):
        self.configure_container()
        evidence = self.home / "evidence"

        def fake_execute(command, cwd, evidence_path, timeout, context=None, stdin=None, extra_env=None):
            mount = next(arg for arg in command if arg.startswith("type=bind,src=") and arg.endswith(",dst=/workspace"))
            checkout = Path(mount[len("type=bind,src="):-len(",dst=/workspace")])
            (checkout / "src" / "feature.py").write_text("VALUE = 42\n", encoding="utf-8")
            return 'FACTORY_RESULT {"status":"blocked","summary":"blocked"}'

        with patch.object(factory, "execute", side_effect=fake_execute), \
                self.assertRaises(factory.FactoryError):
            factory.invoke(self.repo, self.config, "Task", evidence, "developer", "feature")
        self.assertEqual((self.repo / "src" / "feature.py").read_text(), "VALUE = 0\n")

    @unittest.skipUnless(os.environ.get("FACTORY_LIVE_CONTAINER") == "1", "Opt-in Docker contract")
    def test_real_container_delivery_contract(self):
        self.configure_container()
        script = """
import json, os, pathlib
assert os.geteuid() != 0
assert os.statvfs('/').f_flag & os.ST_RDONLY
assert 'FACTORY_SECRET_PROBE' not in os.environ
assert not pathlib.Path('/var/run/docker.sock').exists()
assert len(list(pathlib.Path('/sys/class/net').iterdir())) == 1
assert pathlib.Path('/factory-input/prompt.txt').read_text()
role = os.environ['FACTORY_ROLE']
task_id = os.environ['FACTORY_TASK_ID']
result = {'status': 'complete', 'summary': 'done'}
if task_id == 'plan':
    result['plan'] = {'tasks': [{'id': 'feature', 'role': 'developer',
        'objective': 'Set VALUE to 42.', 'paths': ['src/*'], 'depends_on': [],
        'acceptance': ['VALUE equals 42.']}]}
elif role == 'developer':
    pathlib.Path('src/feature.py').write_text('VALUE = 42\\n')
elif role == 'reviewer':
    result['verdict'] = 'pass'
print('FACTORY_RESULT ' + json.dumps(result))
"""
        self.config["harness"]["command"] = ["python3", "-c", script, "{prompt_file}"]
        self.save_config()
        self.commit()
        with patch.dict(os.environ, {"FACTORY_SECRET_PROBE": "not for the container"}):
            plan = factory.plan_factory(self.repo, self.config, "Set VALUE to 42.",
                                        self.repo / ".factory" / "plans" / "test.json")
            result = factory.run_factory(self.repo, self.config, plan["tasks"])
        self.assertEqual(result["status"], "succeeded")
        self.assertEqual(result["review"]["verdict"], "pass")
        for gate in ("build", "test", "acceptance"):
            self.assertEqual(result["gates"][gate]["status"], "passed")
        self.assertEqual(factory.git(self.repo, "show", f"{result['branch']}:src/feature.py"), "VALUE = 42")

    @unittest.skipUnless(os.environ.get("FACTORY_LIVE_CONTAINER") == "1", "Opt-in Docker contract")
    def test_timeout_removes_the_container(self):
        self.configure_container()
        self.config["harness"]["command"] = [
            "python3", "-c", "import time; time.sleep(30)", "{prompt_file}",
        ]
        self.config["limits"]["harness_timeout_seconds"] = 3
        execute = factory.execute
        names = []

        def capture(command, *args, **kwargs):
            names.append(command[command.index("--name") + 1])
            return execute(command, *args, **kwargs)

        with patch.object(factory, "execute", side_effect=capture), \
                self.assertRaisesRegex(factory.FactoryError, "timeout"):
            factory.invoke(self.repo, self.config, "Task", self.home / "evidence", "developer", "feature")
        self.assertEqual(len(names), 1)
        result = subprocess.run(["docker", "inspect", names[0]], capture_output=True)
        self.assertNotEqual(result.returncode, 0)


@unittest.skipUnless(os.environ.get("FACTORY_LIVE_COPILOT") == "1", "Opt-in live harness contract")
class LiveCopilotTests(Fixture):
    def test_real_copilot_delivery_contract(self):
        adapter = os.environ.get("FACTORY_LIVE_COPILOT_ADAPTER", "copilot")
        if adapter not in ("copilot", "agency-copilot"):
            self.fail("Unsupported live Copilot adapter.")
        self.config["harness"] = factory.read_json(ROOT / "presets" / "harnesses" / f"{adapter}.json")
        self.config["harness"]["model"] = os.environ.get("FACTORY_LIVE_COPILOT_MODEL")
        self.config["harness"]["command"].append("--no-auto-update")
        self.config["limits"]["harness_timeout_seconds"] = 180
        self.save_config()
        self.commit()
        invoke = factory.invoke

        def invoke_with_editor(repo, config, prompt, evidence, role, task_id):
            if role == "developer" and os.environ.get("FACTORY_LIVE_OPEN_VSCODE") == "1":
                command = ["code", str(repo)]
                if os.name == "nt":
                    command = ["cmd.exe", "/d", "/c", *command]
                subprocess.run(command, cwd=ROOT, check=True, timeout=60)
                time.sleep(4)
                prompt = "The test operator opened this checkout in VS Code before this call.\n\n" + prompt
            return invoke(repo, config, prompt, evidence, role, task_id)

        try:
            with patch.object(factory, "invoke", side_effect=invoke_with_editor):
                result = factory.run_factory(self.repo, self.config, [task()])
        except factory.FactoryError:
            for path in (self.repo / ".factory" / "runs").rglob("harness*.log"):
                text = path.read_text(encoding="utf-8", errors="replace")[-5000:]
                print(text.encode("ascii", errors="backslashreplace").decode("ascii"))
            raise
        self.assertEqual(result["status"], "succeeded")
        self.assertEqual(result["review"]["verdict"], "pass")
        for gate in ("build", "test", "acceptance"):
            self.assertEqual(result["gates"][gate]["status"], "passed")
        self.assertEqual(factory.git(self.repo, "show", f"{result['branch']}:src/feature.py"), "VALUE = 42")


if __name__ == "__main__":
    unittest.main()
