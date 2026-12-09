"""Pin newer stable upstream releases without executing upstream code."""

import json
import re
import subprocess
from pathlib import Path

from build import FORMATS, ROOT, recipes


def newer_tag(current, release):
    tag = release.get("tag_name")
    if release.get("draft") is not False or release.get("prerelease") is not False:
        return None
    if not isinstance(tag, str) or not re.fullmatch(
        r"v[0-9]+(?:\.[0-9]+)+",
        tag
    ):
        return None

    def version(value):
        return tuple(map(int, value[1:].split(".")))

    return tag if version(tag) > version(current) else None


def release_commit(repository, tag):
    ref = f"refs/tags/{tag}"
    listing = subprocess.check_output(
        [
            "git",
            "ls-remote",
            "--exit-code",
            f"https://github.com/{repository}.git",
            ref,
            ref + "^{}"
        ],
        text=True, timeout=30,
    )
    refs = {name: sha for sha, name in (line.split("\t") for line in listing.splitlines())}
    commit = refs.get(ref + "^{}") or refs.get(ref)
    if not commit or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError(f"{repository}: could not resolve {tag}")
    return commit


def update(directory):
    reviewed = {}
    for kind in FORMATS:
        reviewed.update(recipes(directory, kind))
    pending = []
    for path in sorted(directory.glob("*/*/package.json")):
        recipe = reviewed[path.parent.name]
        repository = recipe["repository"]
        release = json.loads(subprocess.check_output(
            [
                "gh",
                "api",
                f"repos/{repository}/releases/latest"
            ], text=True, timeout=30,
        ))
        if tag := newer_tag(recipe["tag"], release):
            pending.append((
                path,
                dict(recipe, tag=tag, commit=release_commit(repository, tag))
            ))
    for path, recipe in pending:
        path.write_text(json.dumps(recipe, indent=4) + "\n", encoding="utf-8")
        print(f"{path.parent.name}: {recipe['tag']} ({recipe['commit']})")


if __name__ == "__main__":
    update(ROOT / "packages")
