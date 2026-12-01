# Benchmarks

M2 benchmark spikes (docs/DESIGN.md milestone 2; issues #3 and #14).

- `assets/gen_assets.py` - synthetic test assets (12 MP JPEG, EXIF JPEG). No real photos.
- `cpp/`, `rust/`, `python/` - identical workloads in each runtime (issue #14).
- `run_suite.sh` - builds nothing; runs the whole shootout and writes
  `docs/BENCHMARK-LANGUAGE.md` (median of N runs, ops/sec + peak RSS + cold start).

Everything runs in the Debian 11 (Bullseye) CI container, cgroup-limited to
4 GB RAM and 2 CPUs to approximate the PR4100. AVX code paths are off.
Container numbers are ESTIMATES - the on-device self-test
(docs/DEVICE-TEST.md) stays the authority.

## Workloads (issue #14)

1. SHA-256 over a 12 MP file stream
2. EXIF parse of a synthetic JPEG
3. JPEG decode via each runtime's realistic libjpeg-turbo-class path
4. HTTP + JSON request handling (local-API shape)
5. SQLite batch writes
6. ncnn inference FFI overhead - deferred to the ncnn spike (issue #3),
   which builds ncnn anyway; results will be appended to the same doc.

Go is a reference candidate per the owner decision and is skipped unless its
inclusion is trivial; the shootout compares C++ vs Rust vs Python.

## Compiled dependency cache identity

The three ncnn consumers run in Debian11 containers. Their compiled dependency
cache is exact-only and binds the build script (including pinned source digest
and flags), container OS identity, machine architecture, compiler, CMake and
protobuf compiler versions. Unrelated application release metadata is excluded.
There is deliberately no broad restore prefix for compiled output. A toolchain
or recipe change starts cold. The script emits no credentials or input data.

A hit remains an optimization, not evidence of a successful application build.
A file manifest checks restored installed outputs and the build recipe. Missing,
changed or symlinked files discard the restored work directory and rebuild from
the hash-checked source archive. This detects corruption, not a malicious writer
that can replace both files and manifest; trusted cache-writer scope is still
required. Existing build and package verification steps still run. The separate pinned
model ZIP cache and its digest verification are unchanged. No images, private
models, reports, runtime data or test results are added to the compiled cache.
