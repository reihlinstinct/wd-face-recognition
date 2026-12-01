"""Synthetic offline cache-identity regressions, no compilation or downloads."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "ncnn_cache", ROOT / "scripts/ci/ncnn_cache_identity.py"
)
cache = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cache)


def test_every_compatibility_input_changes_identity():
    base = (
        b"pinned source and flags",
        b"container-os",
        "x86_64",
        {"c++": "12", "cmake": "3", "protoc": "3"},
    )
    before = cache.fingerprint(*base)
    variants = [
        (b"changed flags", base[1], base[2], base[3]),
        (base[0], b"new-os", base[2], base[3]),
        (base[0], base[1], "aarch64", base[3]),
    ]
    for name in base[3]:
        tools = dict(base[3])
        tools[name] += "-new"
        variants.append((*base[:3], tools))
    assert all(cache.fingerprint(*values) != before for values in variants)
    assert cache.fingerprint(*base) == before
    assert cache.fingerprint(*base[:3], dict(reversed(list(base[3].items())))) == before


def test_all_consumers_use_exact_compiled_identity_without_prefix():
    for name in ("bench-ncnn.yml", "demo.yml", "package.yml"):
        text = (ROOT / ".github/workflows" / name).read_text()
        assert "run: python3 scripts/ci/ncnn_cache_identity.py" in text
        assert "key: ${{ steps.ncnn-cache.outputs.key }}" in text
        assert "ncnn-20261020-noavx-v2" not in text
        assert "restore-keys:" not in text
        assert (
            "bench/ncnn/build-ncnn.sh /tmp/ncnn-build" in text
            or "packaging/build-apkg.sh" in text
        )


def test_identity_source_excludes_project_version_and_private_state():
    text = (ROOT / "scripts/ci/ncnn_cache_identity.py").read_text()
    assert "pyproject.toml" not in text
    assert "package.json" not in text
    assert "build-ncnn.sh" in text
    assert "GITHUB_OUTPUT" in text


def test_manifest_rejects_corrupt_incomplete_extra_and_symlink_outputs(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "ncnn_manifest", ROOT / "scripts/ci/ncnn_cache_manifest.py"
    )
    manifest = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(manifest)
    import json

    prefix = tmp_path / "install"
    (prefix / "lib").mkdir(parents=True)
    (prefix / "bin").mkdir()
    (prefix / "lib/libncnn.a").write_bytes(b"synthetic library")
    converter = prefix / "bin/onnx2ncnn"
    converter.write_bytes(b"synthetic not executed")
    converter.chmod(0o755)
    assert not manifest.verify(tmp_path)
    saved = manifest.snapshot(tmp_path)
    (tmp_path / manifest.MANIFEST).write_text(json.dumps(saved))
    assert manifest.verify(tmp_path)
    converter.write_bytes(b"corrupted")
    assert not manifest.verify(tmp_path)
    converter.write_bytes(b"synthetic not executed")
    extra = prefix / "unexpected"
    extra.write_text("extra")
    assert not manifest.verify(tmp_path)
    extra.unlink()
    converter.chmod(0o644)
    assert not manifest.verify(tmp_path)
    converter.chmod(0o755)
    converter.unlink()
    converter.symlink_to(prefix / "lib/libncnn.a")
    assert not manifest.verify(tmp_path)
