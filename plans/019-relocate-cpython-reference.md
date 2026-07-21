# 019 — Relocate the CPython CSV Reference Snapshot

Status: Implemented  
Completed: 2026-07-21

## Summary

Move the immutable CPython 3.14.6 CSV test snapshot from the project root's
test-oriented directory into a dedicated versioned reference location:
`reference/cpython-3.14.6/test_csv.py`.

## Changes

- Move the snapshot without modifying its contents.
- Remove the empty `test_from_cpython` directory.
- Update the active agent rule and historical plan references to the new path.
- Keep the snapshot outside `test/` so the MicroPython runner cannot discover
  it as an executable test module.

## Verification

- Preserve Git object hash `7327c1bd5f505307cfab30451e870a730810d85e`.
- Confirm no references to the former snapshot location remain.
- Confirm `run_tests.py` still discovers tests only under `test/`.
- Require the locked MicroPython suite to run 152 tests with 14 skips and no
  failures or errors.
- Require `git diff --check` to pass.

## Assumptions

- The relocated snapshot remains immutable and is never deployed to the
  microcontroller.
- No runtime behavior or test case changes are included.
