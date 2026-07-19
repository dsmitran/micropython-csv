# 002 — Lazy `DictReader` and `DictWriter`

Status: Implemented  
Completed: 2026-07-19

## Summary

Add the core CPython dictionary CSV interfaces while preserving the package's
streaming, memory-conscious behavior. Dictionary readers retain only their
field names and current result row; dictionary writers stream field values
through the existing chunked writer.

## Public API

- `DictReader(csvfile, fieldnames=None, restkey=None, restval=None,
  dialect="excel", **fmtparams)`
  - Infers field names lazily from the first record when omitted.
  - Returns dictionaries and skips blank records.
  - Stores surplus fields under `restkey` and fills missing fields with
    `restval`.
  - Exposes `fieldnames`, `restkey`, `restval`, `dialect`, `reader`, and
    physical-input `line_num`.
- `DictWriter(csvfile, fieldnames, restval="", extrasaction="raise",
  dialect="excel", **fmtparams)`
  - Writes values in field-name order and fills missing values with `restval`.
  - Supports case-insensitive `extrasaction="raise"` and `"ignore"`.
  - Provides `writeheader()`, `writerow()`, and lazy `writerows()`.
  - Propagates the existing writer's return values and write errors.

## Implementation

- Reuse `reader()` and `writer()` so dictionary operations inherit all
  dialect, quoting, field-limit, strict-mode, and 64-character chunk behavior.
- Materialize one-pass field-name iterators once; retain reusable sequences
  without copying them.
- Build each result dictionary in field order. When a record has surplus
  values, reuse the parsed row list for `restkey` instead of allocating a
  sliced copy.
- Stream dictionary values with a generator rather than building an
  intermediate value list.
- Validate extra dictionary keys with an explicit loop, avoiding dictionary
  view set operations that MicroPython does not support.
- Write headers directly from `fieldnames` to avoid a temporary header
  dictionary.

## Tests and Documentation

- Added coverage for lazy header inference, explicit and iterator field names,
  multiline records, blank records, duplicate headers, quoted empty values,
  `restkey`, `restval`, and physical `line_num`.
- Added writer coverage for header returns, field order, missing and extra
  keys, case-insensitive actions, lazy row iteration, write failures, and
  bounded output chunks.
- Updated `README.md` with dictionary examples, constructor behavior, memory
  characteristics, and compatibility status.
- Verified with MicroPython 1.28.0.4:

  `micropython run_tests.py` reports 27 tests and 0 failures.

## Assumptions and Compatibility

- Inputs and outputs remain text streams; encoding is the caller's
  responsibility.
- Field names are normal hashable mapping keys. One-pass iterators are
  converted to lists because the names must be reused for every row.
- A returned dictionary and its values must still fit in RAM.
- `dialect` exposes the resolved dialect object. `writeheader()` intentionally
  avoids CPython's temporary dictionary, which only changes behavior for
  pathological duplicate-equal or unhashable field names.
