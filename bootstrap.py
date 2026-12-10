#!/usr/bin/env python3
"""Install a self-contained factory without a package manager or network access."""

import argparse
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent


def install(target, stack="generic", harness="copilot", copilot_agent=False, github_actions=False):
    target = Path(target).resolve()
    if not target.is_dir():
        raise ValueError("Create the target project directory first.")
    if target.is_symlink() or (target / ".factory").is_symlink():
        raise ValueError("The factory destination must not be a symbolic link.")
    manifest_path = target / ".factory" / "installation.json"
    if not manifest_path.resolve().is_relative_to(target) or manifest_path.is_symlink():
        raise ValueError("The installation manifest must remain inside the project.")
    previous = {}
    if manifest_path.exists():
        previous = json.loads(manifest_path.read_text(encoding="utf-8"))["files"]
    config = json.loads((ROOT / "presets" / "base.json").read_text(encoding="utf-8"))
    config["harness"] = json.loads(
        (ROOT / "presets" / "harnesses" / f"{harness}.json").read_text(encoding="utf-8")
    )
    stack_config = json.loads(
        (ROOT / "presets" / "stacks" / f"{stack}.json").read_text(encoding="utf-8")
    )
    config["commands"].update(stack_config["commands"])
    assets = {
        ".factory/factory.py": (ROOT / "factory.py").read_bytes(),
        ".factory/config.json": (json.dumps(config, indent=2) + "\n").encode(),
        ".factory/.gitignore": b"runs/\nplans/\nrun.lock\n__pycache__/\n",
        ".factory/tasks.example.json": (ROOT / "examples" / "tasks.json").read_bytes(),
        ".factory/README.md": (ROOT / "templates" / "PROJECT.md").read_bytes(),
    }
    for role in sorted((ROOT / "roles").glob("*.md")):
        assets[f".factory/roles/{role.name}"] = role.read_bytes()
    if copilot_agent:
        assets[".github/agents/factory.agent.md"] = (
            ROOT / "templates" / "factory.agent.md"
        ).read_bytes()
    if github_actions:
        assets[".github/workflows/factory-verify.yml"] = (
            ROOT / "templates" / "factory-verify.yml"
        ).read_bytes()
    for relative, content in assets.items():
        path = target / relative
        if not path.resolve().is_relative_to(target):
            raise ValueError(f"Destination escapes the project: {relative}")
        if path.exists() and path.read_bytes() != content:
            if relative == ".factory/config.json":
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if previous.get(relative) != digest:
                raise ValueError(f"Refuse to overwrite a modified or unowned file: {relative}")
    installed = dict(previous)
    for relative, content in assets.items():
        path = target / relative
        if relative == ".factory/config.json" and path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        installed[relative] = hashlib.sha256(content).hexdigest()
    manifest = {"schema_version": 1, "files": installed}
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return target


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--stack", choices=["generic", "python", "dotnet"], default="generic")
    parser.add_argument("--harness", choices=["copilot", "agency-copilot", "custom"], default="copilot")
    parser.add_argument("--copilot-agent", action="store_true")
    parser.add_argument("--github-actions", action="store_true")
    args = parser.parse_args(argv)
    try:
        target = install(args.target, args.stack, args.harness, args.copilot_agent, args.github_actions)
    except (ValueError, KeyError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Installed factory in {target / '.factory'}")
    print("Adapt .factory/config.json to the project. Existing configuration stays unchanged.")
    print("Run: python .factory/factory.py doctor")
    return 0


if __name__ == "__main__":
    sys.exit(main())
