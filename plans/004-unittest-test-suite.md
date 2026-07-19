# 004 — MicroPython `unittest` Test Suite

Status: Implemented  
Completed: 2026-07-19

## Summary

Replace the custom plain-function testing style with MicroPython-lib's
`unittest.TestCase` classes while preserving all 111 tests, the existing
compatibility adaptations, and the CPython source structure.

No CSV public API changes are part of this plan.

## Implementation

- Convert the ten project-native tests into methods on
  `TestMicroPythonCsv(unittest.TestCase)`.
- Restore the adapted CPython suite's original class hierarchy and method
  names: `Test_Csv`, the dialect test classes, `TestDictFields`,
  `TestDialectValidity`, `TestUnicode`, `KeyOrderingTest`, and `MiscTestCase`.
- Restore `TestCsvBase` and instance helpers including `_write_test()`,
  `_read_test()`, and `readerAssertEqual()`.
- Replace plain test assertions and custom exception helpers with the
  MicroPython-lib `TestCase` methods used by the source suite, including
  `assertEqual`, `assertIs`, `assertIsNone`, `assertTrue`, `assertRaises`, and
  `subTest`.
- Retain the in-memory text stream, constant-storage permutation generator,
  33 exclusions, reduced field sizes, and other MicroPython compatibility
  adaptations from plan 003.
- Add direct-execution guards to both test files. Each invokes
  `unittest.main()` and exits with status 1 when the result is unsuccessful.

## Runner and Documentation

- Rewrite `run_tests.py` to load sorted `test_*.py` files, discover local
  `unittest.TestCase` subclasses without `inspect` or package discovery, add
  them to one `unittest.TestSuite`, and run it with `TextTestRunner`.
- Exit with status 1 when the aggregate result contains failures or errors.
- Document MicroPython-lib `unittest` as an external, test-only prerequisite;
  do not vendor it or add a CPython package dependency.
- Keep `micropython run_tests.py` as the primary test command.

## Verification

- Aggregate discovery runs exactly 111 tests: ten native tests and 101
  CPython-derived tests.
- `micropython run_tests.py` completes with zero failures and errors.
- Direct execution of `test/test_csv.py` runs ten tests successfully.
- Direct execution of `test/test_csv_cpython.py` runs 101 tests successfully.
- An isolated, deliberately failing `TestCase` reports one failure and exits
  with status 1.
- Verification uses the API available in MicroPython-lib `unittest` 0.11.0.
  The locked `jonnor-micropython` package is version `1.28.0.4`, and its
  embedded interpreter reports `1.29.0-preview`.

## Assumptions

- `unittest` is installed in the target MicroPython environment and importable
  on `sys.path`.
- `unittest` remains an external test-only prerequisite.
- The CSV implementation and the 33 intentional CPython-test exclusions are
  unchanged.
