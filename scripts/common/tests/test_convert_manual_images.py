"""Tests for convert_manual_images.py: a screenshot goes in as lossless WebP only when its pixels survive, and
what it cannot keep stops instead of being written.

Needs cwebp and dwebp; skipped without them.

Run: python3 -m unittest discover -s scripts/common/tests -p test_convert_manual_images.py  (all of them: ./scripts/common/test_scripts.sh)
"""

import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "common" / "convert_manual_images.py"
TOOLS = shutil.which("cwebp") and shutil.which("dwebp")


def png(path: pathlib.Path, depth=8, ctype=6, w=5, h=4):
    """A small PNG whose pixels differ from each other (filter 0 on every row)."""
    channels = {2: 3, 6: 4, 3: 1, 0: 1}[ctype]
    rows = b""
    for y in range(h):
        row = bytearray([0])
        for x in range(w):
            for c in range(channels):
                v = (x * 50 + y * 30 + c * 70) % 256
                row += bytes([v, (v * 7) % 256]) if depth == 16 else bytes([v])
        rows += bytes(row)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, depth, ctype, 0, 0, 0))
    if ctype == 3:
        data += chunk(b"PLTE", bytes(range(256)) * 3)
    data += chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
    path.write_bytes(data)
    return path


@unittest.skipUnless(TOOLS, "cwebp and dwebp were not found")
class ConvertManualImages(unittest.TestCase):
    def setUp(self):
        self.root = pathlib.Path(tempfile.mkdtemp(prefix="convert-manual-images-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.out = self.root / "website/public/images/ios/clipboard"

    def run_script(self, *args):
        r = subprocess.run([sys.executable, "-I", str(SCRIPT), "--root", str(self.root), *map(str, args)],
                           capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def test_an_8_bit_screenshot_goes_in_losslessly(self):
        for ctype in (2, 6):
            with self.subTest(ctype=ctype):
                source = png(self.root / f"Shot{ctype}.png", ctype=ctype)
                code, output = self.run_script("ios", "clipboard", source)
                self.assertEqual(code, 0, output)
                self.assertTrue((self.out / f"Shot{ctype}.webp").is_file())
                self.assertIn("depth 8", output)
                self.assertIn(f"/images/ios/clipboard/Shot{ctype}.webp", output)

    def test_an_existing_webp_is_kept_without_replace(self):
        source = png(self.root / "Shot.png")
        self.assertEqual(self.run_script("ios", "clipboard", source)[0], 0)
        code, output = self.run_script("ios", "clipboard", source)
        self.assertEqual(code, 1, output)
        self.assertIn("already there", output)
        self.assertEqual(self.run_script("ios", "clipboard", source, "--replace")[0], 0)

    def test_a_16_bit_screenshot_stops_unless_allowed(self):
        source = png(self.root / "Deep.png", depth=16)
        code, output = self.run_script("ios", "clipboard", source)
        self.assertEqual(code, 1, output)
        self.assertIn("16-bit", output)
        self.assertFalse((self.out / "Deep.webp").exists())
        code, output = self.run_script("ios", "clipboard", source, "--allow-16-bit")
        self.assertEqual(code, 0, output)
        self.assertIn("depth 16->8", output)

    def test_a_palette_png_stops(self):
        code, output = self.run_script("ios", "clipboard", png(self.root / "Palette.png", ctype=3))
        self.assertEqual(code, 1, output)
        self.assertIn("save it as RGB(A)", output)

    def test_a_name_that_is_not_a_url_part_stops(self):
        code, output = self.run_script("ios", "clipboard", png(self.root / "Shot 1.png"))
        self.assertEqual(code, 1, output)
        self.assertIn("letters, digits", output)

    def test_an_unknown_os_or_feature_is_a_usage_error(self):
        source = png(self.root / "Shot.png")
        self.assertEqual(self.run_script("mac", "clipboard", source)[0], 2)
        self.assertEqual(self.run_script("ios", "Clipboard", source)[0], 2)


if __name__ == "__main__":
    unittest.main()
