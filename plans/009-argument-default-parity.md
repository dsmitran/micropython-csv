# 009 — Match CPython Argument and Default Semantics

Status: Implemented  
Completed: 2026-07-21

## Summary

Match CPython's handling of `quotechar=None` and invalid `writerow()` inputs
without adding buffering or changing the documented CSV API.

## Implementation

- Distinguish an omitted or `None` dialect from an explicitly supplied source
  dialect for direct `reader()`, `writer()`, and `register_dialect()` calls.
  Use Excel values as defaults in the former case.
- Infer `QUOTE_NONE` when `quotechar=None` is supplied and neither formatting
  parameters nor a source dialect explicitly define `quoting`.
- Preserve explicit dialect precedence. In particular, overriding only
  `quotechar=None` on the registered `"excel"` dialect remains invalid because
  that dialect explicitly defines `QUOTE_MINIMAL`.
- Keep the `DictReader` and `DictWriter` defaults as the explicit `"excel"`
  dialect, matching CPython.
- Convert only a `TypeError` raised while acquiring the row iterator in
  `writerow()` to `csv.Error`. Preserve errors raised after iteration starts,
  and leave `writerows(None)` as `TypeError`.

## Tests and Documentation

- Restore the original CPython assertions for `quotechar=None` and
  `writerow(None)` without adding or removing CPython-derived test cases.
- Add native coverage for dialect and quoting precedence, registry inference,
  dictionary API defaults, non-iterable rows, iterator-acquisition errors,
  later error propagation, unchanged output after failure, and writer reuse.
- Document the defaulting precedence and `writerow()` error behavior.

## Verification

- Require 14 native tests to pass.
- Require 134 CPython-derived tests with 15 skips to pass.
- Require 148 aggregate tests with 15 skips and zero failures or errors.
- Repeat all test commands using locked `jonnor-micropython==1.28.0.4` and
  require `git diff --check` to pass.

## Assumptions

- Exact CPython dialect precedence is required, including the distinction
  between an omitted dialect and explicit `"excel"`.
- Exact exception text remains outside the compatibility contract.
- No package-version change, `writerows()` behavior change, or unrelated
  validation change is included.
