# 021 — Add the CPython 3.14.6 CSV C Core Reference

Status: Implemented  
Completed: 2026-07-21

## Summary

Complete the CPython 3.14.6 CSV compatibility oracle with byte-for-byte
snapshots of the low-level C implementation and its generated Argument Clinic
header.

## Changes

- Add `Modules/_csv.c` as `reference/cpython-3.14.6/_csv.c`.
- Add its generated `Modules/clinic/_csv.c.h` dependency under `clinic/`.
- Record both source paths and Git blob hashes in the provenance manifest.
- Extend the agent rule to protect the entire reference bundle.
- Leave the MicroPython runtime, active tests, and discovery unchanged.

## Verification

- Require `_csv.c` hash `fd681f81a3b1972e00958ecfac216f536cbf843b`.
- Require `_csv.c.h` hash `b8dd8ac35fac599a6858e9692608ffde059959fe`.
- Compare both snapshots byte-for-byte with the checked-out CPython `v3.14.6`
  sources.
- Require the locked MicroPython suite to run 152 tests with 14 skips and no
  failures or errors.
- Require `git diff --check` to pass.

## Assumptions

- The generated Clinic header is part of the implementation reference because
  `_csv.c` includes it directly.
- Reference C sources are development-only and are never built or deployed to
  the Pico 2 W.
