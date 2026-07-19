# 003 — Source-Faithful CPython CSV Test Port

Status: Implemented  
Completed: 2026-07-19

## Summary

Port the supported CPython CSV tests as one-to-one top-level MicroPython
functions. Preserve original class and method identity, test data, assertion
sequence, and source ordering wherever MicroPython permits. Keep only the
project-native tests that verify streaming, memory, or lazy behavior beyond
the CPython suite.

No public CSV API changes are part of this plan. The tested surface includes
the lazy `DictReader` and `DictWriter` added by plan 002.

## Implementation

- Add `test/test_csv_cpython.py` with 101 portable source tests named
  `test_cpython_<OriginalClass>__<original_method>`.
- Retain the CPython copyright and source provenance, with functions grouped
  in the original class order.
- Keep `run_tests.py` unchanged and replace unavailable test infrastructure
  with a small seekable text stream, plain assertions, exception helpers,
  ordinary loops, and `try/finally` cleanup.
- Reduce `test/test_csv.py` to ten MicroPython-specific checks covering public
  constants, reader and dictionary laziness, physical line counts, text-only
  input, the 1024-character field limit, 64-character writer chunks, one-pass
  iterators, writer return values, and error propagation.

## Compatibility Adaptations

- Remove `QUOTE_STRINGS` and `QUOTE_NOTNULL` subcases, dialect immutability
  assertions, and exact exception-message checks.
- Validate dialect classes through `reader()` or `writer()`, and represent the
  unsupported named Unix dialect with an equivalent local dialect class.
- Omit registry-name and `dialect=None` branches from the dialect-application
  test.
- Use 193-character writer fields and 257-character reader fields instead of
  CPython's large allocation cases, restoring `field_size_limit()` in
  `finally`.
- Replace `itertools` with a constant-storage permutation generator while
  still checking all 120 five-key orders. Replace `OrderedDict`, `dedent`, and
  `itertools.chain` with MicroPython-compatible equivalents.
- Accept this package's documented `TypeError` for a non-iterable row and set
  `QUOTE_NONE` explicitly when testing `quotechar=None`.

## Coverage and Exclusions

- Port all portable core reader/writer, Excel and escaped dialect, dictionary,
  dialect-validation, Unicode, key-ordering, and `csv.Error` subclass tests.
- Port all 25 `TestDictFields` methods.
- Exclude exactly 33 source methods: C-parser reentrancy, unsupported dialect
  registry/copy/pickle behavior, array-port-specific checks, `Sniffer`, CPython
  leak tests, `_csv` internals, import and `__all__` checks, and deprecated
  version metadata.

## Verification

- Verify the inventory contains 101 adapted CPython tests plus ten retained
  MicroPython-specific tests.
- Run:

  `uv run --isolated --offline --no-project --with jonnor-micropython==1.28.0.4 micropython run_tests.py`

- Acceptance is 111 tests and zero failures.
- The locked package version is `1.28.0.4`; its embedded interpreter identifies
  itself as MicroPython `1.29.0-preview`.

## Assumptions

- The locked project runner is the completion gate; a separate upstream
  MicroPython 1.28 executable is not required.
- The committed lazy dictionary implementation and plan 002 remain unchanged.
