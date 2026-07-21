# 011 — CPython Compatibility Review

Status: Completed
Completed: 2026-07-21

## Summary

Review the five highest-value CPython compatibility areas without changing the
CSV implementation or test inventory. Public application behavior takes
priority over reducing the remaining 14 skipped CPython-derived tests.

The audit used the bundled CPython test source, CPython 3.14.6, and the locked
`jonnor-micropython==1.28.0.4` package, whose embedded interpreter reports
MicroPython `1.29.0-preview`.

## Ranked Remediation Backlog

| Rank | Work item | Classification | Value | Complexity | Memory impact | Proposed tests |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Canonical dialect defaults and registry hardening | Parity defects | High | Low–medium | One bounded canonical snapshot; snapshot hardening is neutral or smaller | +2 native |
| 2 | Writer callback, return, and failure contract | Parity defects plus intentional streaming constraints | High | Medium | O(1) for return fixes; atomic rows would be unbounded and are excluded | +2 native |
| 3 | Public exports, signatures, and object shape | Parity defects | Medium | Medium | Small fixed `__all__` and property/backing-state cost | +1 native |
| 4 | Reader exceptional-state bookkeeping | Parity defects plus one nonconforming-iterator edge | Medium | Low | Neutral; removing the exhaustion latch saves one boolean | +1 native |
| 5 | Cross-port value types and bounded-resource coverage | Mixed parity, portability, and robustness | Medium | Medium | Tests remain bounded; no production allocation required initially | +1 native |

If all recommendations are implemented as separate follow-ups, the projected
suite is 156 tests: 22 native tests plus the unchanged 134 CPython-derived
tests, with the same 14 source tests skipped.

## Review Findings

### 1. Dialect Defaults and Registry Invariants

- **Parity defect:** omitted and `None` dialects currently resolve through the
  registered `"excel"` entry. CPython uses canonical Excel defaults
  independently, so direct `reader()`, `writer()`, and `register_dialect()`
  continue to work after `"excel"` is replaced or removed. Explicit
  `"excel"`, `DictReader`, and `DictWriter` should continue to use the registry.
- **Parity defect:** immutable snapshots expose a writable `_values` backing
  attribute and permit arbitrary instance attributes. Reassigning or deleting
  `_values` can mutate or break a registered dialect.
- **Parity defect:** a custom dialect's `quoting` getter and
  `skipinitialspace.__bool__()` can be evaluated twice. Invalid formatting
  keywords are also rejected only after source getters run. Validate keyword
  names first, capture each source value once, and normalize each boolean once.
- **Validated:** failed registration is atomic; source mutation after
  registration does not affect snapshots; old readers survive replacement or
  removal; registry-list isolation and built-in lifecycle behave correctly.
- Registry ordering and unusual exception suppression from CPython's optional
  C attribute lookup are undocumented and remain cross-port exclusions.

### 2. Writer Callback and Failure Semantics

- **Parity defect:** for a row emitted with one sink callback, CPython returns
  that callback's exact result. The current writer converts arbitrary and
  boolean results to `None`. Preserve exact single-callback passthrough.
- **Parity defect:** a sink that reenters the same writer can contaminate the
  outer return counter. Isolate per-invocation return accounting with bounded
  state.
- **Intentional constraint:** records longer than 64 characters require
  multiple callbacks. Integer results are summed and any non-integer result
  makes the final result `None`; exact CPython passthrough is impossible without
  buffering the complete row.
- **Intentional constraint:** a late iterator, conversion, escaping, or sink
  failure can leave already-flushed chunks in the destination. Reentrant sink
  output can also interleave at a chunk boundary. Document these streaming
  consequences instead of adding unbounded atomic buffering.
- **Validated:** pending output is discarded after failures and the writer can
  be reused without leaking a buffered suffix or stale return counters.

### 3. Public API and Object Model

- **Parity defect:** the module lacks CPython's exact 21-name `__all__`.
- **Parity defect:** reader/writer `dialect` and reader `line_num` are writable;
  CPython exposes them as read-only. `DictReader.dialect` returns a resolved
  snapshot here instead of the supplied dialect argument, while CPython
  `DictWriter` has no direct `dialect` attribute.
- **Parity defect:** `reader(csvfile=...)`, `writer(csvfile=...)`,
  `register_dialect(name=...)`, and `writerow(row=...)` accept keywords that
  CPython rejects as positional-only. Conversely,
  `field_size_limit(new_limit=...)` is accepted by CPython but rejected here.
- **Intentional constraint:** negative field limits remain rejected and the
  default remains 1024 rather than CPython's larger host-oriented default.
- Dialect copy/pickle behavior, generic typing aliases, private `_csv` types,
  and deprecated `__version__` metadata remain unsupported and low priority.

### 4. Reader Exceptional-State Recovery

- **Parity defect:** `line_num` is incremented before a yielded value is
  validated as text. CPython increments only after validation, producing a
  one-line difference after non-text input.
- **Low-priority parity defect:** `_exhausted` permanently latches the first
  `StopIteration`, while CPython polls a source again. Removing the latch would
  match resumable custom iterators and save one boolean, but such iterators
  violate the usual permanent-exhaustion convention.
- **Validated:** 47,288 bounded differential parser cases produced no mismatch
  for conforming text sources. Source errors, strict malformed records,
  field-limit failures, quoted/escaped multiline reentry, buffer cleanup,
  source consumption, and reuse behaved correctly.
- The 1024-character limit and early, non-consuming reentrancy rejection remain
  intentional MicroPython constraints. Boundaries at 63/64/65 and
  1023/1024/1025 behaved correctly, including cumulative multiline fields.

### 5. Cross-Port and Resource Behavior

- **Parity defect:** `QUOTE_NONNUMERIC` recognizes only built-in
  `int`/`float`/`complex` values. CPython's numeric protocol leaves a custom
  numeric object unquoted, while this implementation quotes the same value.
- **Validated:** numeric `array.array` rows using `i`, `f`, and `d` typecodes
  write correctly on the locked port. The CPython `w` character typecode is not
  available, so source array tests remain skipped for cross-port stability.
- **Robustness follow-up:** sample analysis is bounded, but a caller-provided
  Sniffer delimiter string is unbounded and duplicate filtering is quadratic.
  Define a deterministic delimiter-candidate CPU bound without changing normal
  inference.
- **Validated:** importing this package added only `csv` to `sys.modules` and
  did not import `re`. Diagnostic reader/writer, registry, and Sniffer loops
  showed no linear retained-heap growth after initial allocation; exact heap
  thresholds remain unsuitable for portable tests.
- Add bounded native coverage for supported arrays, custom numeric objects,
  delimiter-candidate limits, and repeat-use cleanup. Keep CPython refcount
  tests skipped.

## Verification and Test Policy

- Keep all 134 CPython-derived test identities and their source order.
- Do not modify source-derived bodies merely to accommodate port-dependent
  modules; put portable compatibility matrices in `test/test_csv_extra.py`.
- Consolidate the proposed coverage into seven native methods: two dialect,
  two writer, one public API, one reader recovery, and one cross-port/resource
  method. Extend the existing reentrancy method without increasing its count.
- Continue requiring the locked MicroPython suite and `git diff --check` for
  each remediation plan.

## Assumptions and Exclusions

- Bounded memory remains the governing constraint. The 64-character writer
  chunks, 1024-character field default, and bounded Sniffer sample remain.
- Public behavior is prioritized over skip-count reduction and exact exception
  wording.
- CPython refcount instrumentation, C type instantiation, deprecated metadata,
  and unavailable port-specific typecodes remain outside scope.
- This audit records findings only. Each accepted remediation receives its own
  implementation plan.
