#!/usr/bin/env python3
"""Scan and optionally recompress images under content/."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
IMAGE_EXTS = {".webp", ".jpg", ".jpeg", ".png"}


def inspect(path: Path) -> dict:
    size = path.stat().st_size
    info: dict = {"path": str(path.relative_to(ROOT)), "bytes": size, "kb": round(size / 1024, 1)}
    with Image.open(path) as im:
        info["size"] = im.size
        info["mode"] = im.mode
        if path.suffix.lower() == ".webp":
            info["lossless"] = bool(im.info.get("lossless", 0))
    return info


def should_optimize(meta: dict, min_kb: float) -> bool:
    if meta["kb"] < min_kb:
        return False
    p = meta["path"].lower()
    if p.endswith(".webp") and meta.get("lossless"):
        return True
    return meta["kb"] >= min_kb


def optimize(path: Path, quality: int = 82, max_width: int = 1920) -> tuple[int, int]:
    before = path.stat().st_size
    with Image.open(path) as im:
        if max_width and im.width > max_width:
            ratio = max_width / im.width
            im = im.resize((max_width, int(im.height * ratio)), Image.Resampling.LANCZOS)
        ext = path.suffix.lower()
        if ext == ".webp":
            if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                im = im.convert("RGBA")
                im.save(path, "WEBP", quality=quality, method=6, lossless=False)
            else:
                im.convert("RGB").save(path, "WEBP", quality=quality, method=6, lossless=False)
        elif ext in {".jpg", ".jpeg"}:
            im.convert("RGB").save(path, "JPEG", quality=quality, optimize=True, progressive=True)
        elif ext == ".png":
            im.save(path, "PNG", optimize=True, compress_level=9)
        else:
            return before, before
    after = path.stat().st_size
    return before, after


def collect_files() -> list[Path]:
    files: list[Path] = []
    for p in CONTENT.rglob("*"):
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
            files.append(p)
    return sorted(files)


def cmd_scan(min_kb: float) -> int:
    rows = [inspect(p) for p in collect_files()]
    heavy = [r for r in rows if should_optimize(r, min_kb)]
    lossless = [r for r in rows if r["path"].lower().endswith(".webp") and r.get("lossless")]

    print(f"Total images in content/: {len(rows)}")
    print(f"Lossless WebP: {len(lossless)}")
    print(f"Flagged (>={min_kb} KB or lossless WebP): {len(heavy)}")
    for r in sorted(heavy, key=lambda x: -x["bytes"])[:40]:
        flag = "lossless" if r.get("lossless") else "large"
        print(f"  [{flag}] {r['kb']:>7.1f} KB  {r['size']}  {r['path']}")
    return 0


def cmd_optimize(min_kb: float, quality: int, max_width: int, dry_run: bool) -> int:
    changed = []
    for path in collect_files():
        meta = inspect(path)
        if not should_optimize(meta, min_kb):
            continue
        if dry_run:
            changed.append({"path": meta["path"], "kb": meta["kb"], "dry_run": True})
            continue
        before, after = optimize(path, quality=quality, max_width=max_width)
        if after < before:
            changed.append(
                {
                    "path": meta["path"],
                    "before_kb": round(before / 1024, 1),
                    "after_kb": round(after / 1024, 1),
                }
            )
    print(json.dumps({"optimized": len(changed), "files": changed}, indent=2, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    scan_p = sub.add_parser("scan", help="List heavy/lossless images")
    scan_p.add_argument("--min-kb", type=float, default=150.0)
    opt_p = sub.add_parser("optimize", help="Recompress heavy/lossless images in place")
    opt_p.add_argument("--min-kb", type=float, default=150.0)
    opt_p.add_argument("--quality", type=int, default=82)
    opt_p.add_argument("--max-width", type=int, default=1920)
    opt_p.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.cmd == "scan":
        return cmd_scan(args.min_kb)
    return cmd_optimize(args.min_kb, args.quality, args.max_width, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())