# 007 — Dialect Registry and Unix Dialect

Status: Implemented  
Completed: 2026-07-19

## Summary

Add CPython-compatible dialect registration and the Unix dialect. Named
dialects use process-local, validated, immutable snapshots while preserving the
package's incremental reader and writer behavior.

## Implementation

- Add `register_dialect()`, `unregister_dialect()`, `get_dialect()`, and
  `list_dialects()` with CPython-compatible name handling and error categories.
- Validate registrations before atomically replacing an existing entry. Store
  a snapshot of the resolved settings so later changes to the source class or
  instance cannot affect the registered dialect.
- Register `"excel"`, `"excel-tab"`, and `"unix"` during import. Add
  `unix_dialect` with `\n` record termination and `QUOTE_ALL`.
- Resolve string dialect arguments through the registry, treat `dialect=None`
  as Excel, and return immutable tuple-backed dialect snapshots.
- Add CPython-style `Dialect` placeholders and construction-time validation,
  converting invalid dialect types to `csv.Error` while retaining `ValueError`
  for invalid newline and ambiguous-character combinations.
- Retain bounded per-entry storage: the registry holds one fixed-size snapshot
  for each registered name and releases it when that name is unregistered.

## Tests and Documentation

- Restore the four CPython registry tests, incomplete-dialect coverage,
  registered-name and `dialect=None` branches, direct validation, dialect
  immutability assertions, and the original named Unix dialect tests.
- Add native coverage for built-in Unix behavior and the registry lifecycle,
  including overrides, snapshots, immutability, list isolation, replacement,
  cleanup, and error propagation.
- Keep `Sniffer`, dialect copy behavior, and dialect pickle behavior outside the
  supported compatibility surface.
- Document the public APIs, immutable snapshots, Unix behavior, and registry
  memory model.

## Verification

- Require 12 native tests to pass.
- Require 134 CPython-derived tests with 28 skips to pass.
- Require 146 aggregate tests with 28 skips and zero failures or errors.
- Repeat all test commands using locked `jonnor-micropython==1.28.0.4` and
  require `git diff --check` to pass.

## Assumptions

- The registry is process-local and intentionally retains one immutable
  snapshot per name.
- Built-in names may be replaced or unregistered, matching CPython.
- Exact CPython exception text, copy behavior, and pickle behavior remain
  outside the supported surface.
- No package-version bump or unrelated API change is included.
