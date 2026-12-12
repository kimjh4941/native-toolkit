"""Convert the manual's PNG images to lossless WebP under website/public/images/ (stage 1 design v2, 5.1).

- images/<os>/<feature>/x.png -> website/public/images/<os>/<feature>/x.webp, with mac -> macos and the
  images directly under <os>/ (Example_Top.png) -> <os>/overview/
- the images routes.toml lists as unused are not converted
- cwebp -lossless -exact -z 9 -metadata none; every output is decoded again (dwebp -pam) and its pixels are
  compared with the PNG's (decoded here with zlib). WebP holds 8 bits a sample: a 16-bit PNG is compared with
  the high byte of each sample, which is what cwebp keeps, and images.tsv says so (`depth` 16->8). The two
  16-bit screenshots of 1.15.0 lose less than one 8-bit step a sample (checked 2026-12-12: max 0.93).
- writes ledger/images.tsv: source, output, sizes, dimensions, SHA-256 of both

Usage: python3 -I convert_images.py
"""
from __future__ import annotations

import hashlib
import struct
import subprocess
import sys
import tempfile
import tomllib
import zlib
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[5]
SRC = ROOT / "manual/1.15.0/images"
OUT = ROOT / "website/public/images"
OS_DIR = {"android": "android", "ios": "ios", "mac": "macos", "windows": "windows"}
OPTIONS = ["-lossless", "-exact", "-z", "9", "-metadata", "none", "-quiet"]


def png_rgba(path: Path) -> tuple[int, int, bytes, int]:
    """Decode a non-interlaced 8- or 16-bit RGB/RGBA PNG to 8-bit RGBA (a 16-bit sample: its high byte),
    and its bit depth."""
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    pos = 8
    idat = b""
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos : pos + 8])
        body = data[pos + 8 : pos + 8 + length]
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    assert interlace == 0 and ctype in (2, 6) and depth in (8, 16), (path, depth, ctype, interlace)
    channels = 3 if ctype == 2 else 4
    bpp = channels * depth // 8
    stride = w * bpp
    raw = zlib.decompress(idat)
    rows = []
    prev = bytearray(stride)
    i = 0
    for _ in range(h):
        f = raw[i]
        line = bytearray(raw[i + 1 : i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1:
                line[x] = (line[x] + a) & 255
            elif f == 2:
                line[x] = (line[x] + b) & 255
            elif f == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line))
        prev = line
    out = bytearray()
    for line in rows:
        if depth == 16:
            line = line[0::2]
        if channels == 3:
            px = bytearray(w * 4)
            px[0::4], px[1::4], px[2::4] = line[0::3], line[1::3], line[2::3]
            px[3::4] = b"\xff" * w
            line = bytes(px)
        out += line
    return w, h, bytes(out), depth


def pam_rgba(path: Path) -> tuple[int, int, bytes]:
    data = path.read_bytes()
    head, _, body = data.partition(b"ENDHDR\n")
    fields = dict(l.split(b" ", 1) for l in head.split(b"\n")[1:] if b" " in l)
    w, h, depth = int(fields[b"WIDTH"]), int(fields[b"HEIGHT"]), int(fields[b"DEPTH"])
    assert depth == 4 and int(fields[b"MAXVAL"]) == 255
    return w, h, body


def main() -> int:
    cfg = tomllib.loads((TOOLS.parent / "routes.toml").read_text(encoding="utf-8"))
    unused = {u.removeprefix("images/") for u in cfg["images"]["unused"]}
    version = subprocess.run(["cwebp", "-version"], capture_output=True, text=True).stdout.split()[0]
    rows = [f"# cwebp {version} {' '.join(OPTIONS)}", "source\toutput\twidth\theight\tdepth\tsource_bytes\toutput_bytes\tsource_sha256\toutput_sha256"]
    failures = 0
    total_in = total_out = 0
    if OUT.exists():
        for p in OUT.rglob("*.webp"):
            p.unlink()
    with tempfile.TemporaryDirectory() as tmp:
        for png in sorted(SRC.rglob("*.png")):
            rel = png.relative_to(SRC).as_posix()
            if rel in unused:
                continue
            parts = rel.split("/")
            os_dir = OS_DIR[parts[0]]
            feature = parts[1] if len(parts) == 3 else "overview"
            out = OUT / os_dir / feature / (png.stem + ".webp")
            out.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["cwebp", *OPTIONS, str(png), "-o", str(out)], check=True)
            pam = Path(tmp) / "x.pam"
            subprocess.run(["dwebp", "-quiet", str(out), "-pam", "-o", str(pam)], check=True)
            *a, depth = png_rgba(png)
            a = tuple(a)
            b = pam_rgba(pam)
            if a != b:
                print("FAIL", rel, "pixels differ")
                failures += 1
            sin, sout = png.stat().st_size, out.stat().st_size
            total_in += sin
            total_out += sout
            rows.append(
                f"manual/1.15.0/images/{rel}\twebsite/public/images/{out.relative_to(OUT).as_posix()}\t{a[0]}\t{a[1]}\t{'8' if depth == 8 else '16->8'}\t{sin}\t{sout}\t"
                f"{hashlib.sha256(png.read_bytes()).hexdigest()}\t{hashlib.sha256(out.read_bytes()).hexdigest()}"
            )
    (TOOLS.parent / "ledger" / "images.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"converted {len(rows) - 2}, {total_in / 2**20:.1f} MiB -> {total_out / 2**20:.1f} MiB, failures {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
