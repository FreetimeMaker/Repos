import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build


class RecipeTests(unittest.TestCase):
    def test_select_formats_and_reject_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            recipe = dict(
                repository="Owner/Project",
                tag="v1.2.3",
                commit="a" * 40,
                formats=["apt"]
            )
            path = root / "apps/player/package.json"
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(recipe))
            self.assertEqual(build.recipes(root, "apt"), {"player": recipe})
            self.assertEqual(build.recipes(root, "yum"), {})
            duplicate = root / "tools/player/package.json"
            duplicate.parent.mkdir(parents=True)
            duplicate.write_text(json.dumps(recipe))
            with self.assertRaisesRegex(ValueError, "duplicate recipe"):
                build.recipes(root, "apt")

    def test_moved_tag_fails_before_container_starts(self):
        recipe = dict(
            repository="Owner/Project",
            tag="v1.2.3",
            commit="a" * 40
        )
        with patch.object(build, "run") as run, patch.object(
            build.subprocess, "check_output", return_value="b" * 40
        ):
            with self.assertRaisesRegex(ValueError, "pinned commit"):
                build.build("player", recipe, "deb", Path("unused"))
            self.assertEqual(run.call_count, 1)
