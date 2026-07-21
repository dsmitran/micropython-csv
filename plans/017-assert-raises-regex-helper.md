# 017 — MicroPython `assertRaisesRegex` Compatibility Helper

Status: Implemented  
Completed: 2026-07-21

## Summary

Add a test-only, MicroPython-compatible `assertRaisesRegex` fallback and
restore the seven corresponding statements from the bundled CPython 3.14.6
CSV tests.

Production CSV behavior and the 151-test total remain unchanged.

## Implementation

- Support context-manager and callable forms, unanchored searches, captured
  exceptions, callable argument forwarding, custom context messages, and
  string or compiled patterns.
- Fail for missing or nonmatching expected exceptions and propagate unexpected
  exception types.
- Release temporary matcher and context references after each assertion.
- Install the fallback on `unittest.TestCase` only when no native
  `assertRaisesRegex` exists, leaving CPython's implementation untouched.
- Restore all three reader-newline and four `Sniffer` assertions verbatim from
  the bundled source without changing test identities or class inheritance.

## Documentation

- Document the fallback as test-only and bounded by MicroPython 1.28's `re`
  syntax.
- Keep the production `csv` package dependency-free.

## Verification

- A temporary MicroPython probe covers both calling forms and all fallback
  success and failure paths without adding a committed test method.
- The locked MicroPython run reports 134 CPython-derived tests with 14 skips,
  17 native tests, and 151 aggregate tests with no failures or errors.
- Testing uses `jonnor-micropython==1.28.0.4`, MicroPython-lib
  `unittest==0.11.0`, and MicroPython-lib `itertools==0.2.3`.
- CPython 3.14.6 retains its native method and passes the 134-test suite.
- All seven restored statements match the bundled source, all 134 test
  identities remain in source order, and `git diff --check` passes.

## Assumptions

- Conditional modification of `unittest.TestCase` is intentional.
- The committed test count remains 151, so helper-only edge cases are covered
  by the implementation-time probe.
- Full CPython regular-expression syntax remains outside scope.
