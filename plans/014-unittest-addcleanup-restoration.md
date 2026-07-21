# 014 — Restore MicroPython `unittest.addCleanup`

Status: Implemented  
Completed: 2026-07-21

## Summary

MicroPython-lib `unittest` 0.11.0 supports `TestCase.addCleanup()` and runs
registered cleanups in LIFO order after successful, failed, and skipped tests.
Remove the compatibility workaround and restore the original CPython test
structure.

## Test Changes

- Restore `self.addCleanup(csv.unregister_dialect, name)` in
  `TestDialectRegistry.test_registry`, `test_register_kwargs`, and
  `test_register_kwargs_override`.
- Remove the three incorrect compatibility comments and their replacement
  `try/finally` blocks.
- Preserve the original CPython assertion order, indentation, and blank lines.
- Leave genuine source `try/finally` blocks and native-test cleanup logic
  unchanged.
- Do not change CSV code, the runner, public APIs, or test identities.

## Verification

- `micropython test/test_csv.py` reports 134 tests, 14 skipped, and no failures
  or errors.
- `micropython test/test_csv_extra.py` reports 17 successful tests.
- `micropython run_tests.py` reports 151 tests, 14 skipped, and no failures or
  errors.
- The locked `jonnor-micropython==1.28.0.4` commands report the same totals.
- `git diff --check` passes.

## Assumptions

- MicroPython-lib `unittest` 0.11.0 remains the supported external test
  dependency.
- Only the three CPython source methods using `addCleanup()` are changed.
- Existing low-memory runner and documentation changes are preserved.
