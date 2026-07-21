# 016 — Restore `itertools.chain` in the CPython-Derived Test

Status: Implemented  
Completed: 2026-07-21

## Summary

Restore `TestDictFields.test_read_dict_fieldnames_chain` from the bundled
CPython source and use MicroPython-lib's lazy `itertools.chain()` in the test.
Runtime CSV functionality remains dependency-free.

## Implementation

- Restore the method-local `import itertools` and the original
  `for row in itertools.chain([first], reader):` loop.
- Remove the obsolete compatibility comment and manual first-row assertions.
- Retain the custom streaming `permutations` helper because MicroPython-lib
  `itertools` does not provide `permutations` and the helper has bounded memory
  use.
- Leave CSV code, public APIs, test identities, and project dependencies
  unchanged.

## Documentation

- Document `unittest` and `itertools` as external MicroPython-lib test
  prerequisites, importable under their standard module names.
- Record MicroPython-lib `itertools` 0.2.3 as the tested version while allowing
  firmware-provided implementations with compatible lazy `chain()` behavior.
- Do not vendor either test dependency.

## Verification

- The restored method matches the bundled CPython source.
- The CPython-derived suite remains 134 tests with 14 skips.
- The native suite remains 17 tests, and the aggregate runner remains 151
  tests with 14 skips and no failures or errors.
- The same totals are required with locked
  `jonnor-micropython==1.28.0.4`, with MicroPython-lib `unittest` and
  `itertools` available on `MICROPYPATH`.
- `git diff --check` passes.

## Assumptions

- MicroPython-lib `itertools` remains an external test-only dependency.
- A firmware-provided `itertools` module is compatible when `chain()` is lazy
  and follows the standard iteration behavior.
- No other `itertools` compatibility adaptations are restored in this change.
