#!/usr/bin/env python3
"""Keep the newest three builds without rewriting F-Droid YAML scalars."""

from pathlib import Path

import yaml


def prune(text):
    document = yaml.compose(text)
    if document is None:
        return text
    fields = {key.value: value for key, value in document.value}
    builds = fields.get("Builds")
    if builds is None or len(builds.value) <= 3:
        return text
    if builds.flow_style:
        raise ValueError("Expected block-style Builds")
    codes = [
        next(
            int(value.value) for key, value in build.value if key.value == "versionCode"
        )
        for build in builds.value
    ]
    keep = set(sorted(range(len(codes)), key=codes.__getitem__)[-3:])
    current = fields.get("CurrentVersionCode")
    if (
        current is not None
        and int(current.value) in codes
        and not any(codes[index] == int(current.value) for index in keep)
    ):
        raise ValueError("Pruning would remove CurrentVersionCode")
    lines = text.splitlines(keepends=True)
    for index in reversed(range(len(codes))):
        if index not in keep:
            build = builds.value[index]
            end = build.end_mark.line + bool(build.end_mark.column)
            if index + 1 < len(codes):
                end = builds.value[index + 1].start_mark.line
            del lines[build.start_mark.line : end]
    return "".join(lines)


if __name__ == "__main__":
    for path in sorted(Path("metadata").glob("*.yml")):
        original = path.read_bytes().decode("utf-8")
        trimmed = prune(original)
        if trimmed != original:
            path.write_bytes(trimmed.encode("utf-8"))
            print(f"Trimmed {path} to three builds")
