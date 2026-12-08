"""Split the official Luma Store export without changing its schema."""

import json
import sys
from pathlib import Path


def split_catalog(source):
    catalog = json.loads(source.read_text(encoding="utf-8"))
    for platform in ("android", "windows", "linux"):
        apps = []
        for app in catalog["apps"]:
            artifacts = [
                artifact
                for artifact in app["platforms"]
                if (artifact["platform"] or "").strip().casefold() == platform
            ]
            if artifacts:
                apps.append({**app, "platforms": artifacts})
        output = source.with_name(f"catalog-{platform}.json")
        output.write_text(
            json.dumps({**catalog, "apps": apps}, ensure_ascii=False, indent=4)
            + "\n",
            encoding="utf-8",
        )
        print(f"Built {output} ({len(apps)} apps)")


if __name__ == "__main__":
    split_catalog(Path(sys.argv[1]))
