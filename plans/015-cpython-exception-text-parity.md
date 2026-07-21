# 015 — CPython 3.14.6 Exception-Text Parity

Status: Implemented  
Completed: 2026-07-21

## Summary

Restore the exception-message assertions retained in the bundled CPython
3.14.6 `test_csv.py` and update the MicroPython CSV implementation to satisfy
them.

The compatibility contract covers the 23 message checks present in the
upstream suite rather than every runtime-generated CSV failure.

## Implementation

- Restore message validation in the existing nine CPython-derived test
  methods without adding, removing, reordering, or skipping test cases.
- Require exact equality for 15 dialect-validation messages and stable
  substrings for three newline and four `Sniffer` errors.
- Restore the structured `DictWriter` checks for required and excluded message
  fragments, leaving multi-key order unspecified because CPython derives it
  from an unordered set.
- Emit CPython wording for invalid quoting, character, and line-terminator
  configuration; unquoted newlines; and dictionary rows with extra fields.
- Collect all extra dictionary keys for an error message, allocating the
  temporary list only after the first invalid key so valid rows remain
  allocation-neutral.

## Documentation

- Pin the documented exception-message contract to CPython 3.14.6 and the
  bundled source snapshot.
- Keep propagated MicroPython errors, argument-binding text, project-only
  validation, and unasserted messages outside the guarantee.

## Verification

- All 23 restored message checks pass with MicroPython-lib `unittest` 0.11.0.
- The CPython-derived suite remains 134 tests with 14 skips.
- The native suite remains 17 passing tests, and the aggregate runner remains
  151 tests with 14 skips and no failures or errors.
- Locked `jonnor-micropython==1.28.0.4` and isolated CPython 3.14.6 checks pass.
- `git diff --check` passes.

## Assumptions

- CPython 3.14.6 and `reference/cpython-3.14.6/test_csv.py` are the immutable
  wording oracle.
- MicroPython-lib's `assertRaises` context exposes the captured exception as
  `cm.exception`; regex support is not required.
- Normal successful parsing and writing gain no additional allocations.
