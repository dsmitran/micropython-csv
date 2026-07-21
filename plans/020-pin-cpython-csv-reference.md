# 020 — Pin the CPython 3.14.6 CSV Reference Bundle

Status: Implemented  
Completed: 2026-07-21

## Summary

Make `reference/cpython-3.14.6/` an exact, versioned implementation-and-test
oracle by storing byte-for-byte copies of CPython 3.14.6's `Lib/csv.py` and
`Lib/test/test_csv.py` together with provenance metadata.

## Changes

- Add the tagged CPython `csv.py` implementation snapshot.
- Replace the previous post-release `test_csv.py` snapshot with the exact
  CPython 3.14.6 version.
- Record the upstream tag, commit, source paths, blob hashes, license, and six
  later upstream methods retained by the active MicroPython adaptation.
- Extend the agent rules to protect the complete reference bundle.
- Leave `test/test_csv.py`, CSV runtime code, and test discovery unchanged.

## Verification

- Require reference blob hashes
  `0a627ba7a512fa8ab84dc9d442d5724bf2eaf9f2` and
  `a0a1e91777d89345d543b27ee23049162cf3a0a3`.
- Compare both reference files byte-for-byte with the checked-out CPython
  `v3.14.6` sources.
- Confirm the active adapted test file remains unchanged.
- Require the locked MicroPython suite to run 152 tests with 14 skips and no
  failures or errors.
- Require `git diff --check` to pass.

## Assumptions

- The six documented post-3.14.6 tests remain intentional additions to the
  adapted suite and are not copied into the exact reference snapshot.
- Reference files are development-only and are not deployed to the Pico 2 W.
