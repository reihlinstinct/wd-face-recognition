#!/usr/bin/env python3
"""Identify the compiled ncnn cache by build recipe and actual container toolchain."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "ncnn-build-v3"


def fingerprint(
    recipe: bytes, os_release: bytes, machine: str, tools: dict[str, str]
) -> str:
    """No source version, private input, generated output or broad fallback prefix."""
    digest = hashlib.sha256()
    for value in (
        SCHEMA.encode(),
        recipe,
        os_release,
        machine.encode(),
        json.dumps(tools, sort_keys=True).encode(),
    ):
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)
    return f"{SCHEMA}-{digest.hexdigest()}"


def main() -> None:
    tools = {}
    for tool in ("c++", "cmake", "protoc"):
        result = subprocess.run(
            [tool, "--version"], check=True, capture_output=True, text=True
        )
        tools[tool] = result.stdout
    key = fingerprint(
        (ROOT / "bench/ncnn/build-ncnn.sh").read_bytes()
        + (ROOT / "scripts/ci/ncnn_cache_manifest.py").read_bytes(),
        Path("/etc/os-release").read_bytes(),
        platform.machine(),
        tools,
    )
    output = os.environ.get("GITHUB_OUTPUT")
    if not output:
        raise SystemExit("GITHUB_OUTPUT is required")
    with open(output, "a", encoding="utf-8") as stream:
        stream.write(f"key={key}\n")
    print(f"Compiled dependency cache identity: {key}")


if __name__ == "__main__":
    main()
