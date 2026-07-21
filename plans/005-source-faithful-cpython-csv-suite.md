# 005 — Source-Faithful CPython CSV Suite

Status: Implemented  
Completed: 2026-07-19

## Summary

Rebuild `test/test_csv_cpython.py` from the CPython source so the 101
supported test bodies match their original structure, assertions, data,
comments, formatting, and ordering wherever MicroPython permits.

Keep the CSV implementation, native tests, and runner unchanged. Restore the
33 unsupported source methods as skipped stubs.

## Source-Faithful Rewrite

- Start from `reference/cpython-3.14.6/test_csv.py`, preserving its copyright
  header, class and method order, helper placement, variable names, quote
  style, comments, and assertion sequence. Do not run an autoformatter.
- Restore `BadIterable` and the original shared helpers on `Test_Csv`,
  `TestDialectRegistry`, and `TestCsvBase`.
- Restore source assertion forms, `subTest` blocks, `TemporaryFile(...)`
  arguments, f-strings, `enumerate`, multiline literals,
  `TestUnicode.names`, and the source `test_subclassable` body.
- Use MicroPython's `io.StringIO` with a small `TemporaryFile` wrapper. Keep
  the project-root path bootstrap, local constant-storage `permutations`,
  `OrderedDict = dict` compatibility alias, and result-aware direct guard.

## Compatibility Adaptations

- Use 193-character writer and 257-character reader boundary fields, restoring
  `field_size_limit` in `finally`.
- Omit `QUOTE_STRINGS` and `QUOTE_NOTNULL` cases.
- Expect `TypeError` for `writerow(None)` and specify `QUOTE_NONE` when
  `quotechar=None`.
- Omit dialect immutability assertions and exact exception-message checks.
- Validate dialect classes through `reader` or `writer`, using exact
  `TypeError` or `ValueError` expectations.
- Omit registry-name and `dialect=None` branches from `test_dialect_apply`,
  and use a local Unix-equivalent dialect.
- Replace `itertools.chain`, `textwrap.dedent`, `OrderedDict`, and
  `itertools.permutations` with the documented MicroPython-compatible forms.
- Mark intentional differences with concise `# MicroPython:` comments.

## Skipped Source Tests

- Restore all 33 unsupported source methods in their original classes and
  positions as `self.skipTest(<specific reason>)` stubs.
- Cover the C parser reentrancy test, dialect registry/copy/pickle behavior,
  array-port-specific cases, all `Sniffer` and CPython leak tests, `_csv`
  internals, CPython import/module checks, and deprecated metadata.
- Do not retain unavailable imports, large Sniffer samples, or unsupported
  method bodies.

## Verification

- Confirm all 134 CPython class/method identities occur in source order: 101
  executable adaptations and 33 skipped stubs.
- Require the aggregate suite to run 144 tests with 33 skipped and zero
  failures or errors.
- Require direct execution to run ten native tests successfully and 134
  CPython-derived tests with 33 skipped successfully.
- Run the same checks with locked `jonnor-micropython==1.28.0.4` and require
  `git diff --check` to pass.

## Assumptions

- Skipped tests count toward `testsRun` while leaving `wasSuccessful()` true.
- `io.StringIO` is available on the supported MicroPython runtime.
- No CSV API, runner behavior, or native-test behavior changes are required.
