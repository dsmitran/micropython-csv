# 008 — Bounded, Allocation-Conscious `Sniffer`

Status: Implemented  
Completed: 2026-07-21

## Summary

Implement the documented `csv.Sniffer` interface with CPython-compatible
delimiter, quoting, and header inference while using fixed analysis bounds
suitable for MicroPython.

## Implementation

- Add `Sniffer` with CPython-compatible `preferred`, `sniff(sample,
  delimiters=None)`, `has_header(sample)`, quote-and-delimiter inference, and
  delimiter-frequency inference.
- Return a `Dialect` subclass named `"sniffed"` with the inferred delimiter,
  quote character, double-quote handling, and initial-space handling. Use CRLF,
  `QUOTE_MINIMAL`, and `"` when no quote character is detected.
- Require text inputs, raise `TypeError` for non-string samples or delimiter
  filters, and raise `csv.Error` when no delimiter can be determined.
- Analyze only the first 1024 characters and first 64 physical lines. Scan the
  caller-owned sample by index and avoid regexes, complete-sample splitting,
  retained match lists, `StringIO`, `Counter`, and `defaultdict`.
- Recognize single- and double-quoted fields at field or record boundaries,
  optional spaces after delimiters, and doubled quotes within quoted fields.
- Score delimiter candidates over nonempty lines in cumulative ten-line
  checkpoints. Exclude CR and LF, honor explicit candidate filters, use
  CPython's preferred order, and reject zero-mode or non-majority ties.
- Make `has_header()` retain only the header, current row, and one compact tag
  per column. Inspect at most 21 post-header records and classify consistent
  columns by numeric type or string length before applying CPython's vote.
- Recognize real, exponent, and complex-looking numeric fields without
  requiring complex-number support from the target MicroPython port.

## Tests and Documentation

- Restore all 13 original `TestSniffer` methods, samples, and headers in source
  order. Keep test bodies source-faithful except for explicit strings in place
  of `textwrap.dedent` and `assertRaises` without exact message matching.
- Add native coverage for returned-dialect use, delimiter filtering, NUL
  delimiters, invalid input, undetectable samples, and content ignored beyond
  the character and physical-line bounds.
- Document both public methods, their heuristic nature, fixed analysis window,
  21-record header check, and bounded workspace.

## Verification

- Require 13 native tests to pass.
- Require 134 CPython-derived tests with 15 skips to pass.
- Require 147 aggregate tests with 15 skips and zero failures or errors.
- Repeat all test commands using locked `jonnor-micropython==1.28.0.4` and
  require `git diff --check` to pass.

## Assumptions

- The bundled CPython tests are the behavioral compatibility oracle.
- Prefix analysis is an intentional MicroPython resource bound and may differ
  from CPython when decisive evidence occurs after the window.
- `has_header()` remains a heuristic and can produce false positives or
  negatives.
- Exact exception text, copy and pickle behavior, arrays, refcount tests, and
  CPython-specific metadata remain unsupported.
- No package-version change or new dependency is included.
