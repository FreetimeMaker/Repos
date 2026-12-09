"""Build Linux packages from upstream tags and pinned commits."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FORMATS = {"apt": ("deb", "pool/main"), "yum": ("rpm", "x86_64/Packages")}


def recipes(directory, kind):
    result = {}
    for path in sorted(directory.glob("*/*/package.json")):
        name = path.parent.name
        recipe = json.loads(path.read_text(encoding="utf-8"))
        if name in result or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
            raise ValueError(f"Invalid or duplicate recipe name: {name}")
        result[name] = recipe
        if not (recipe.keys() == {"repository", "tag", "commit", "formats"}
                and re.fullmatch(
                    r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+",
                    recipe["repository"]
                )
                and re.fullmatch(r"v[0-9]+(?:\.[0-9]+)+", recipe["tag"])
                and re.fullmatch(r"[0-9a-f]{40}", recipe["commit"])
                and isinstance(recipe["formats"], list) and recipe["formats"]
                and all(fmt in FORMATS for fmt in recipe["formats"])):
            raise ValueError(f"Invalid source recipe: {path}")
    return {name: recipe for name, recipe in result.items() if kind in recipe["formats"]}


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


def build(name, recipe, target, destination):
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "source"
        run("git", "clone", "--depth=1", "--branch", recipe["tag"], "--",
            f"https://github.com/{recipe['repository']}.git", str(source))
        commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=source,
            text=True
        ).strip()
        if commit != recipe["commit"]:
            raise ValueError(f"{name}: tag no longer points to the pinned commit")
        recipe_dir = next((ROOT / "packages").glob(f"*/{name}"))
        output_dir = Path(tmp) / "output"
        output_dir.mkdir()
        run("docker", "run", "--rm", "--network=none", "--cap-drop=ALL", "--user",
            f"{os.getuid()}:{os.getgid()}", "--mount", f"type=bind,source={source},target=/src",
            "--mount", f"type=bind,source={recipe_dir},target=/recipe,readonly",
            "--mount", f"type=bind,source={output_dir},target=/output",
            "--workdir", "/src", "freetime-linux-builder", "bash", "/recipe/build.sh", target, recipe["tag"][1:])
        artifacts = list(output_dir.glob(f"*.{target}"))
        if len(artifacts) != 1 or artifacts[0].is_symlink() or not artifacts[0].is_file():
            raise ValueError(f"{name}: expected exactly one built .{target} package")
        artifact = artifacts[0]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+~-]*", artifact.name):
            raise ValueError(f"{name}: invalid package filename")
        output = destination / artifact.name
        if output.exists():
            raise ValueError(f"Duplicate built package: {artifact.name}")
        shutil.copyfile(artifact, output)


def main(kind, work):
    target, subdir = FORMATS[kind]
    selected = recipes(ROOT / "packages", kind)
    if not selected:
        raise ValueError(f"No recipes for {kind}; refusing to replace the repository")
    state_name = f"{kind}-source-state.json"
    recipe_files = {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for name in selected
        for path in next((ROOT / "packages").glob(f"*/{name}")).rglob("*")
        if path.is_file()
    }
    state = json.dumps({"fingerprint": os.environ.get(
        "LINUX_GPG_FINGERPRINT",
        ""
    ).upper(),
                        "recipes": selected, "recipe_files": recipe_files, "builder": hashlib.sha256(
                            (ROOT / "Dockerfile").read_bytes() + Path(__file__).read_bytes()
                        ).hexdigest()}, sort_keys=True, indent=2) + "\n"
    previous = ROOT / state_name
    ready = not (os.environ.get("GITHUB_EVENT_NAME") == "schedule" and previous.is_file()
                 and previous.read_text() == state)
    if ready:
        destination = work / kind / subdir
        destination.mkdir(parents=True)
        dockerfile_path = ROOT / "Dockerfile"
        with dockerfile_path.open("rb") as dockerfile:
            run(
                "docker",
                "build",
                "-t",
                "freetime-linux-builder",
                "-",
                stdin=dockerfile
            )
        for name, recipe in selected.items():
            build(name, recipe, target, destination)
        (work / state_name).write_text(state)
    if output := os.environ.get("GITHUB_OUTPUT"):
        with Path(output).open("a") as stream:
            stream.write(f"ready={str(ready).lower()}\n")


if __name__ == "__main__":
    try:
        main(sys.argv[1], Path(sys.argv[2]))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
