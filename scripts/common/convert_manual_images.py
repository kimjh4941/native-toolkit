#!/usr/bin/env python3
"""Put screenshots for the manual into the site as lossless WebP (stage 1 design v2 of
artifact/topics/manual-website, 5.1), and prove that nothing was lost.

Each PNG becomes website/public/images/<os>/<feature>/<name>.webp through
`cwebp -lossless -exact -z 9 -metadata none`; the WebP is decoded again (`dwebp -pam`) and its pixels must be
those of the PNG (decoded here with zlib). The report gives the tool's version and options, the dimensions,
the sizes and the SHA-256 of both files: put it in the commit's or the pull request's description.

A screenshot is an 8-bit RGB or RGBA PNG. WebP holds 8 bits a sample, so a 16-bit PNG stops: save it again as
8-bit, or pass --allow-16-bit to keep the high byte of each sample (what stage 1 did for two screenshots of
1.15.0; the report then says 16->8). Other PNG kinds (palette, grey, interlaced) stop too: save them as RGB(A).
An existing WebP is not replaced without --replace.

Usage: python3 -I scripts/common/convert_manual_images.py <os> <feature> <png>... [--replace] [--allow-16-bit]
Needs cwebp and dwebp (libwebp; `brew install webp`). Python's standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_source  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OPTIONS = ["-lossless", "-exact", "-z", "9", "-metadata", "none", "-quiet"]


class Unreadable(Exception):
    pass


def png_rgba(path: Path) -> tuple[int, int, bytes, int]:
    """Decode a non-interlaced 8- or 16-bit RGB/RGBA PNG to 8-bit RGBA (a 16-bit sample: its high byte), and
    its bit depth."""
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise Unreadable("not a PNG")
    pos, idat, header = 8, b"", None
    while pos + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos : pos + 8])
        body = data[pos + 8 : pos + 8 + length]
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat += body
        pos += 12 + length
    if header is None:
        raise Unreadable("no IHDR")
    w, h, depth, ctype, _, _, interlace = header
    if interlace or ctype not in (2, 6) or depth not in (8, 16):
        raise Unreadable(f"an interlaced, palette or grey PNG (depth {depth}, colour type {ctype}): save it as RGB(A)")
    channels = 3 if ctype == 2 else 4
    bpp = channels * depth // 8
    stride = w * bpp
    raw = zlib.decompress(idat)
    out = bytearray()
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
        prev = line
        row = bytes(line[0::2]) if depth == 16 else bytes(line)
        if channels == 3:
            px = bytearray(w * 4)
            px[0::4], px[1::4], px[2::4] = row[0::3], row[1::3], row[2::3]
            px[3::4] = b"\xff" * w
            row = bytes(px)
        out += row
    return w, h, bytes(out), depth


def pam_rgba(path: Path) -> tuple[int, int, bytes]:
    head, _, body = path.read_bytes().partition(b"ENDHDR\n")
    fields = dict(line.split(b" ", 1) for line in head.split(b"\n")[1:] if b" " in line)
    if int(fields[b"DEPTH"]) != 4 or int(fields[b"MAXVAL"]) != 255:
        raise Unreadable("dwebp did not write 8-bit RGBA")
    return int(fields[b"WIDTH"]), int(fields[b"HEIGHT"]), body


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Put PNG screenshots into website/public/images as lossless WebP.")
    ap.add_argument("os", choices=docs_source.OSES)
    ap.add_argument("feature", help="the page's name in guide/<os>/ (clipboard, share, ...)")
    ap.add_argument("pngs", nargs="+", type=Path)
    ap.add_argument("--replace", action="store_true", help="replace a WebP that is already there")
    ap.add_argument("--allow-16-bit", action="store_true", help="keep the high byte of a 16-bit PNG's samples")
    ap.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if not re.fullmatch(r"[a-z0-9-]+", args.feature):
        print(f"error: the feature {args.feature!r} is not a page name ([a-z0-9-])", file=sys.stderr)
        return 2
    missing = [tool for tool in ("cwebp", "dwebp") if shutil.which(tool) is None]
    if missing:
        print(f"error: {', '.join(missing)} not found (libwebp; brew install webp)", file=sys.stderr)
        return 2
    version = subprocess.run(["cwebp", "-version"], capture_output=True, text=True).stdout.split()[0]
    folder = args.root / "website/public/images" / args.os / args.feature
    print(f"cwebp {version} {' '.join(OPTIONS)}")
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        for png in args.pngs:
            out = folder / (png.stem + ".webp")
            shown = out.relative_to(args.root).as_posix()
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", png.stem):
                print(f"FAIL {png}: name the file with letters, digits, _ . - only (it becomes part of a URL)")
                failures += 1
                continue
            if out.exists() and not args.replace:
                print(f"FAIL {png}: {shown} is already there (--replace to replace it)")
                failures += 1
                continue
            try:
                w, h, pixels, depth = png_rgba(png)
            except (OSError, Unreadable, zlib.error, struct.error) as e:
                print(f"FAIL {png}: {e}")
                failures += 1
                continue
            if depth == 16 and not args.allow_16_bit:
                print(f"FAIL {png}: a 16-bit PNG; save it as 8-bit, or pass --allow-16-bit to keep the high byte")
                failures += 1
                continue
            work = Path(tmp) / out.name
            subprocess.run(["cwebp", *OPTIONS, str(png), "-o", str(work)], check=True)
            pam = Path(tmp) / "x.pam"
            subprocess.run(["dwebp", "-quiet", str(work), "-pam", "-o", str(pam)], check=True)
            if (w, h, pixels) != pam_rgba(pam):
                print(f"FAIL {png}: the WebP's pixels are not the PNG's; nothing written")
                failures += 1
                continue
            folder.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(work, out)
            print(f"OK   {png.name} -> {shown}  {w}x{h}  depth {'8' if depth == 8 else '16->8'}  "
                  f"{png.stat().st_size} -> {out.stat().st_size} bytes  "
                  f"sha256 {hashlib.sha256(png.read_bytes()).hexdigest()} -> {hashlib.sha256(out.read_bytes()).hexdigest()}")
            print(f"     write it as /images/{args.os}/{args.feature}/{out.name}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
