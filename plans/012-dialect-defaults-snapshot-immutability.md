# 012 — Canonical Dialect Defaults and Immutable Snapshots

Status: Implemented
Completed: 2026-07-21

## Summary

Decouple implicit Excel defaults from the mutable `"excel"` registry and
prevent normal mutation of resolved dialect snapshots. No public APIs,
dependencies, buffering, or package version change is included.

## Implementation

- Retain the initially validated Excel snapshot as a private canonical default
  during module initialization.
- Resolve omitted or `None` dialects for direct `reader()`, `writer()`, and
  `register_dialect()` calls from that canonical snapshot.
- Keep explicit `"excel"` arguments and `DictReader` and `DictWriter` defaults
  registry-backed.
- Preserve `quotechar=None` inference: an implicit or `None` dialect without
  explicit `quoting` infers `QUOTE_NONE`, while explicit `"excel"` inherits its
  registered quoting mode.
- Initialize `_Dialect._values` with `object.__setattr__`, then reject every
  normal attribute assignment or deletion, including public fields, `_values`,
  and arbitrary attributes.
- Reuse the canonical snapshot for implicit calls and registrations instead of
  allocating a snapshot per call. Avoid `__slots__` and `namedtuple`, whose
  behavior would not provide the intended portable object model.

## Tests and Documentation

- Add native coverage proving that omitted and `None` dialects retain canonical
  comma and CRLF behavior after `"excel"` is replaced or unregistered, while
  explicit `"excel"` and dictionary APIs remain registry-backed.
- Add native coverage proving that registered, implicit, and overridden
  snapshots reject assignment and deletion of dialect fields, `_values`, and
  arbitrary attributes without changing their behavior.
- Preserve and restore the original `"excel"` registration and remove temporary
  registry names through `try/finally`.
- Leave all 134 CPython-derived cases unchanged.
- Document default precedence, snapshot immutability, and the single retained
  canonical snapshot.

## Verification

- Require 17 native tests to pass.
- Require 134 CPython-derived tests with 14 skips to pass.
- Require 151 aggregate tests with 14 skips and zero failures or errors.
- Repeat all test commands using locked `jonnor-micropython==1.28.0.4`, compare
  normal, replaced, and unregistered `"excel"` behavior with CPython, and
  require `git diff --check` to pass.

## Assumptions

- Snapshot identity is undocumented; sharing the canonical snapshot is
  acceptable.
- Immutability covers the normal attribute interface. Deliberate reflective
  mutation through `object.__setattr__` remains an unsupported pure-Python
  escape hatch.
- Custom getter evaluation counts and formatting-keyword validation order
  remain separate remediation work.
- Dialect copy and pickle behavior remain unsupported.
