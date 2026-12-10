#!/usr/bin/env python3
"""Match the extra alignment step in the Luma Store 4.4.4 release."""

import sys
from pathlib import Path

import yaml

path = Path(sys.argv[1])
metadata = yaml.safe_load(path.read_bytes())
for build in metadata.get("Builds", []):
    if int(build["versionCode"]) != 34:
        continue
    command = (
        '"$ANDROID_HOME/build-tools/35.0.0/zipalign" '
        '-f -P 16 4 "$$OUT$$" "$$OUT$$.aligned" '
        '&& mv -- "$$OUT$$.aligned" "$$OUT$$"'
    )
    commands = build.setdefault("postbuild", [])
    if command not in commands:
        commands.append(command)
        path.write_text(
            yaml.safe_dump(metadata, sort_keys=False),
            encoding="utf-8"
        )
    break
