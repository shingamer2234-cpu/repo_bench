# Scope and reproducibility

This is a one-use robustness smoke, not another quality benchmark. Only11
synthetic inputs are used:8 existing Round4 4G inputs verified against the
original input SHA256 values, and3 light additions. Each has one20s and one120s
paired job,44 solver launches total. No locked dataset is opened.

Own method uses the exact production `solve.py`, `solver_v2.py`, `safety.py`
and original dependencies with their existing relative directory layout.
The payload contains byte-identical source copies and existing own native
artifacts. The plan records all hashes. This is neither control90 nor5C.
CLI budget/thread arguments are supplied for this measurement, without editing
default files or silently replacing an engine. Own seed is42; Minh has no seed
CLI flag, so its own unchanged seed policy applies.

Minh is cloned outside our checkout on Actions, then built exactly via the
README's `bash scripts/build_sparrow.sh`. The script's own application of its
Sparrow patch is part of the author's prescribed build. We do not change that
script, its patch, or solver sources. Every case clones the same recorded
commit. Tracked files are checked clean before/after build and measurement.
No Minh source or patch is copied into a commit in any repository. The shared
build artifact contains only compiled executables, build receipt and build log;
it is encrypted. Layouts, solver logs and rows are also encrypted on the
existing public runtime's Actions. Plaintext rows/report go only to private main.

Both methods in a pair execute sequentially on the same runner under `taskset`
with the same1/2/3 CPU affinity and nominal20/120s process deadline. Method order
alternates by case. Solver crashes and checker failures are recorded as data;
they do not cause the measurement harness to retry or repair a solver.

The original4G no-AVX2 input is reused. Its native ELF build artifacts run via
QEMU Nehalem after a CPUID probe confirms AVX=0 and AVX2=0. Python and host
`/proc/cpuinfo` are unchanged. Only installed native build artifacts are wrapped;
no source patch or forced binary selection is made. Rows record native
invocations and exit codes. Zero invocations is incomplete ISA coverage, not a
passing no-AVX2 test. This is not full host emulation.

For early persistence, observe the solver's real output directly. Do not
manufacture a valid baseline on its behalf. The original group7 input is reused,
but the old deliberately sleeping launcher is not used. This group's nominal
120s test stops at115s if still running; both methods have the same cutoff.
The20s test stops at20s. A process which exits before the cutoff did not exercise
forced interruption. Read/parse observations and first/final file verdicts are
recorded; polling cannot prove atomic replacement or safety for every cut time.

An independent Actions job verifies every evidence manifest and regrades the
saved final files with the unchanged original checker. Missing-output PARSE
messages contain archive-specific paths, so compare checker fields and ordered
error codes, retaining the original messages in rows. A valid file after a
timeout remains a valid file, but is not a normally completed run. Complete-kit
count expectations (empty for impossible input, positive otherwise) are reported
separately from checker validity and process status.

## Commands and touched files

- Read only scoped4G plans/fixtures/old rows, production dependency imports,
  existing workflow/operators, and the author's README/build/CLI through GitHub.
- Added `_publish/edge_vs_minh.py`, public runtime
  `e2e26/edge_compare.py`, `.github/workflows/e2e26-edge-vs-minh.yml`, and an
  encrypted own-runtime/synthetic-input payload. No solver/checker edit.
- Local verification: compile both new Python files, parse workflow YAML,
  assert missing-output rejudge equivalence, check valid empty impossible-case
  output, verify exact own-runtime hashes, and run original `solve.py --help`
  for import wiring. No local native solve.
- Execute `python -X utf8 _publish/edge_vs_minh.py` actions:
  `prepare`, `package`, `dispatch`, repeated read-only `status`, `collect`,
  `report`. Dispatch is one-use and pinned to the preregistered runtime commit.
- Packaging uses scoped Git add/commit/push to the existing runtime and private
  main. Artifact collection uses `gh run download`, OpenSSL AES256/PBKDF2 and
  safe tar extraction; it never reruns solvers. Reporting uses scoped staged
  whitespace/key scans and verifies local main equals pushed remote main.
- Deliverables: `docs/khanh/EDGE_VS_MINH.md` (under40 lines), this directory's
  plans/inputs/source hashes/rows/receipt/final guards and own harness snapshots.
  No solver repair, additional quality bench, default change, new public repo or
  continuation is authorized by this measurement. Stop after reporting.
