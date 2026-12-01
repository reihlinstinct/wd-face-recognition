#!/usr/bin/env python3
"""Detect incomplete/corrupt ncnn cache restores, not authenticate cache publishers."""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ".ncnn-install-manifest.json"


def snapshot(work: Path) -> dict:
    prefix = work / "install"
    if not prefix.is_dir() or prefix.is_symlink():
        raise ValueError("missing or symlink install prefix")
    files = {}
    for path in sorted(prefix.rglob("*")):
        if path.is_symlink():
            raise ValueError("symlink in compiled install")
        if path.is_file():
            files[str(path.relative_to(prefix))] = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
    if not {"lib/libncnn.a", "bin/onnx2ncnn"} <= files.keys():
        raise ValueError("required installed outputs missing")
    if not (prefix / "bin/onnx2ncnn").stat().st_mode & 0o111:
        raise ValueError("converter is not executable")
    return {
        "schema": 1,
        "recipe": hashlib.sha256(
            (ROOT / "bench/ncnn/build-ncnn.sh").read_bytes()
        ).hexdigest(),
        "files": files,
    }


def verify(work: Path) -> bool:
    try:
        manifest = work / MANIFEST
        if manifest.is_symlink():
            return False
        return json.loads(manifest.read_text()) == snapshot(work)
    except (ValueError, OSError, json.JSONDecodeError):
        return False


def main() -> None:
    mode, raw_work = sys.argv[1:]
    work = Path(raw_work)
    if mode == "verify":
        raise SystemExit(0 if verify(work) else 1)
    if mode != "write":
        raise SystemExit("expected verify or write")
    (work / MANIFEST).write_text(json.dumps(snapshot(work), sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
