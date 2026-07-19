# 006 — `QUOTE_STRINGS` and `QUOTE_NOTNULL`

Status: Implemented  
Completed: 2026-07-19

## Summary

Add CPython-compatible `QUOTE_STRINGS` and `QUOTE_NOTNULL` behavior without
adding parser state, buffering, or dependencies. `DictReader` and `DictWriter`
inherit the behavior from the underlying reader and writer.

## Implementation

- Add public constants `QUOTE_STRINGS = 4` and `QUOTE_NOTNULL = 5`, and accept
  both during dialect validation.
- For reading, map unquoted empty fields to `None` in both modes. Convert
  nonempty unquoted `QUOTE_STRINGS` fields to `float`; retain quoted fields and
  nonempty `QUOTE_NOTNULL` fields as strings.
- For writing, quote string values under `QUOTE_STRINGS` and every non-`None`
  value under `QUOTE_NOTNULL`. Preserve structural quoting for delimiters,
  quotes, newlines, and lineterminator characters.
- Preserve CPython's empty-record distinctions: quote empty strings, reject a
  sole `None`, retain force-quoting for non-`None` values whose string form is
  empty, and reject ambiguous unquoted `None` fields when a space delimiter is
  combined with `skipinitialspace=True`.
- Preserve streaming, writer chunking, field limits, and existing memory
  behavior.

## Tests and Documentation

- Restore the omitted CPython cases in the three writer quoting tests and two
  reader quoting tests.
- Extend native coverage for constant values, value classification, result
  types, structural quoting, and empty-value edge cases.
- Document both modes in the supported API and compatibility table.

## Verification

- Run eleven native tests successfully.
- Run 134 CPython-derived tests with 33 skips successfully.
- Run 145 aggregate tests with 33 skips and zero failures or errors.
- Repeat using locked `jonnor-micropython==1.28.0.4` and require
  `git diff --check` to pass.

## Assumptions

- The bundled CPython source tests define the required behavior.
- `QUOTE_STRINGS` classifies values only by whether they are strings; it does
  not reuse `_NUMERIC_TYPES`.
- No package-version bump or unrelated API change is included.
