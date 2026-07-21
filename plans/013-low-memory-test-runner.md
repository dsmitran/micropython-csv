# 013 — Low-Memory Pico 2 W Test Runner

Status: Implemented  
Completed: 2026-07-21

## Summary

Replace whole-file `read()` and `exec()` loading with sequential module
imports. Run and unload each test module before loading the next so the runner
does not retain the complete source text or every test namespace at once.

Source modules remain the default. Matching `.mpy` modules provide a fallback
when compiling source still exceeds the available Pico 2 W heap.

## Runner

- Discover sorted, deduplicated module names from `test_*.py` and
  `test_*.mpy`, add `test` to `sys.path`, and import modules normally.
- Preserve discovery of locally defined `unittest.TestCase` classes and
  top-level `test_*` functions.
- Collect garbage before each import, run one module with a fresh
  `unittest.TestResult`, print its failures immediately, and retain only its
  integer counters.
- Remove each completed module from `sys.modules`, release its suite and
  result, and collect garbage before continuing.
- Report module import and suite-level exceptions as errors while continuing
  with later modules. Leave user interrupts uncaught.
- Print one aggregate summary, return a result with accurate counters, and
  exit with status 1 after any failure or error.

## Documentation and Deployment

- Explain sequential loading and the optional `.mpy` workflow in `README.md`.
- Document precompiling the CSV package, both test modules, and the test helper
  using an `mpy-cross` version matching the target firmware.
- Require source-free deployment for precompiled modules because MicroPython
  prefers `.py` when both `.py` and `.mpy` files are present.
- Do not commit generated `.mpy` files or add host-only build tooling.

## Verification

- Source execution reports 151 tests, 14 skips, and no failures or errors.
- Sorted discovery deduplicates `.py` and `.mpy` forms and executes every
  module once.
- Temporary failing and import-error modules prove that later modules still
  run, the final status is failure, and imported modules are unloaded.
- A source-free `.mpy` staging tree using the target's compatible bytecode
  format reports the same 151-test result.
- On a Pico 2 W, try source mode first; use the `.mpy` deployment as the
  required fallback if source compilation still exceeds the available heap.

## Assumptions

- MicroPython-lib `unittest` 0.11.0 remains an external test dependency.
- CSV APIs and CSV test cases are unchanged.
- Detailed failures are printed per module rather than retained until the end
  of the complete suite.
