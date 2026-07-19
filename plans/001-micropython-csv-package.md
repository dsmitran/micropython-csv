# 001 — Basic Memory-Conscious MicroPython `csv` Package

Status: Implemented  
Completed: 2026-07-19

## Summary

Replace the placeholder parser with a dependency-free, pure-MicroPython
implementation modeled on the
[CPython `csv` API](https://docs.python.org/3/library/csv.html), its
[`_csv.c` state machine](https://github.com/python/cpython/blob/3.14/Modules/_csv.c),
and [RFC 4180](https://datatracker.ietf.org/doc/html/rfc4180).

The implementation will stream input and output, avoid loading whole files or
encoded rows, and minimize temporary string allocations following
[MicroPython's constrained-memory guidance](https://docs.micropython.org/en/v1.28.0/reference/constrained.html).

## Public API

Implement in `csv/__init__.py`:

- `reader(csvfile, dialect="excel", **fmtparams)`
  - Iterator returning one row as a list of strings.
  - Exposes `dialect` and physical-input `line_num`.
  - `QUOTE_NONNUMERIC` converts unquoted fields to `float`.
- `writer(csvfile, dialect="excel", **fmtparams)`
  - Exposes `dialect`, `writerow()`, and `writerows()`.
  - Converts `None` to `""`, preserves strings, and applies `str()` to other
    values.
- `Error`, `Dialect`, `excel`, and `excel_tab`.
- `QUOTE_MINIMAL`, `QUOTE_ALL`, `QUOTE_NONNUMERIC`, and `QUOTE_NONE`.
- `field_size_limit()` with a 1024-character default; setting a new nonnegative
  integer returns the previous limit.
- Formatting parameters: `delimiter`, `quotechar`, `escapechar`,
  `doublequote`, `skipinitialspace`, `lineterminator`, `quoting`, and
  `strict`.
- Support built-in names `"excel"` and `"excel-tab"`, plus dialect classes or
  instances, with explicit parameters taking precedence.

Deliberately omit `DictReader`, `DictWriter`, dialect registration, `Sniffer`,
`unix_dialect`, `QUOTE_STRINGS`, and `QUOTE_NOTNULL`.

## Implementation

- Use compact integer parser states corresponding to CPython's start-record,
  start-field, unquoted, quoted, escaped, after-quote, and newline states.
- Support quoted commas, doubled quotes, custom escape characters, empty
  fields, quoted CR/LF content, records spanning input lines, optional final
  terminators, and CRLF/LF/CR input. Writers default to RFC 4180 CRLF output.
- Preserve CPython behavior for blank rows, trailing delimiters, spaces, mixed
  row widths, and text-only input. Do not enforce column counts or interpret
  headers.
- Parse permissively by default. With `strict=True`, raise `csv.Error` for
  unterminated quotes, invalid characters after closing quotes, dangling
  escapes, oversized fields, and invalid input/configuration.
- Buffer fields in reusable 64-character chunks instead of concatenating per
  character. Retain only the current physical input line, current field, and
  completed fields in the current row.
- Stream writer output in reusable chunks of at most 64 encoded characters
  instead of assembling an entire record.
  - `writerow()` returns the sum of integer results from underlying `write()`
    calls, or `None` if any call returns `None`.
  - `writerows()` consumes rows lazily and returns `None`.
  - Correctly quote a single empty field so it round-trips; raise `Error` when
    `QUOTE_NONE` encounters data requiring an unavailable escape character.
- Avoid `re`, `io`, `typing`, enums, dataclasses, import-time registries, and
  CPython-only syntax or modules.

## Tests and Documentation

Expand `test/test_csv.py` to cover:

- RFC 4180 examples, quoted delimiters, doubled quotes, multiline fields,
  CRLF/LF/CR, empty rows and fields, and missing final newlines.
- All supported quote modes, custom dialect parameters, `None`/numeric
  writing, escaping, and read/write round trips.
- Permissive versus strict malformed-input behavior, invalid configurations,
  text-type validation, field limits, and `line_num`.
- Lazy input consumption and a recording output sink proving the writer never
  emits a complete large row in one write.
- `writerow()` return values and error propagation.

Update `README.md` with API examples, the 1024-character field limit, memory
behavior, and an explicit compatibility/omissions table. Acceptance is
`micropython run_tests.py` reporting zero failures.

## Assumptions

- Target runtime is MicroPython 1.28 and text streams; encoding and decoding
  remain the caller's responsibility.
- Compatibility targets core CPython behavior, not exact exception wording or
  every edge case.
- The field limit is measured in characters, matching CPython semantics; the
  complete current result row must still fit in RAM.
- The implementation will be newly written from the documented behavior and
  parser design rather than copying CPython source verbatim.
