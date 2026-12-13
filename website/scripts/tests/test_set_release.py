"""Tests for set_release.py. Run: python3 -m unittest discover -b -s website/scripts/tests"""
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import set_release  # noqa: E402
from site_common import Stop  # noqa: E402

NOW = {"release": "1.15.0", "lib": {"android": "2.0.0", "ios": "2.0.0", "macos": "2.0.0", "windows": "2.0.0"}}


class SetRelease(unittest.TestCase):
    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="set-release-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        (self.root / "website").mkdir()
        self.file = self.root / "website/release.json"
        self.file.write_text(json.dumps(NOW))
        self.artifacts("1.16.0", android="2.1.0")

    def artifacts(self, release, **versions):
        for name, (folder, *patterns) in set_release.ARTIFACTS.items():
            for pattern in patterns:
                path = self.root / "dist" / release / folder / pattern.format(versions.get(name, "2.0.0"))
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("x")
        (self.root / "dist" / release / "windows/windows-native-toolkit-2.0.0.lib").write_text("x")

    def stops(self, reason, version="1.16.0"):
        with self.assertRaises(Stop) as caught:
            set_release.set_release(self.root, version)
        self.assertIn(reason, str(caught.exception))
        self.assertEqual(json.loads(self.file.read_text()), NOW)

    def test_moves_to_what_is_in_dist(self):
        before, now = set_release.set_release(self.root, "1.16.0")
        self.assertEqual((before, now["release"], now["lib"]), (NOW, "1.16.0", {**NOW["lib"], "android": "2.1.0"}))
        self.assertEqual(json.loads(self.file.read_text()), now)
        self.assertEqual(set_release.set_release(self.root, "1.16.0"), (now, now))  # again, with no effect

    def test_what_stops(self):
        ios = self.root / "dist/1.16.0/ios"
        self.stops("is not a version", "1.16")
        self.stops("there is no dist/1.17.0", "1.17.0")
        self.artifacts("1.14.0")
        self.stops("is at 1.15.0 already", "1.14.0")
        (ios / "ios-native-toolkit-2.1.0.xcframework").write_text("x")
        self.stops("1.16.0/ios has ['2.0.0', '2.1.0'] ios-native-toolkit-<version>.xcframework, not one")
        (ios / "ios-native-toolkit-2.0.0.xcframework").unlink()
        self.stops("different versions: ['2.0.0', '2.1.0']")
        (ios / "ios-native-toolkit-capi-2.0.0.xcframework").unlink()
        self.stops("has no ios-native-toolkit-capi-<version>.xcframework")
        shutil.rmtree(ios)
        self.stops("has no ios-native-toolkit-<version>.xcframework")

    def test_a_library_does_not_go_back(self):
        shutil.rmtree(self.root / "dist")
        self.artifacts("1.16.0", macos="1.11.0")
        self.stops("older than those of 1.15.0: ['macos']")

    def test_the_same_version_again_follows_the_artifacts(self):
        set_release.set_release(self.root, "1.16.0")
        written = self.file.read_text()
        set_release.set_release(self.root, "1.16.0")
        self.assertEqual(self.file.read_text(), written)
        shutil.rmtree(self.root / "dist/1.16.0")
        self.artifacts("1.16.0")
        self.assertEqual(set_release.set_release(self.root, "1.16.0")[1]["lib"]["android"], "2.0.0")

    def test_versions_are_compared_as_numbers(self):
        self.artifacts("1.100.0", ios="2.0.0")
        self.assertEqual(set_release.set_release(self.root, "1.100.0")[1]["release"], "1.100.0")


if __name__ == "__main__":
    unittest.main()
