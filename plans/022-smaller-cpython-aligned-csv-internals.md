# 022 — Smaller CPython-Aligned CSV Internals

Status: Implemented  
Completed: 2026-07-21

## Summary

Simplify the pure-Python CSV implementation using CPython's fixed-field
dialect representation and parser invariants while retaining the public API,
bounded streaming, optional Sniffer deployment, and existing test inventory.

The full source is 9.6% smaller, default bytecode is 9.5% smaller, optimized
bytecode is 9.6% smaller, retained import heap is lower, and representative
reader, writer, and Sniffer workloads are faster.

## Core Implementation

- Resolve dialects through a fixed ordered list and store immutable snapshots
  as tuples instead of constructing temporary dictionaries.
- Validate formatting-key names before source getters, read each getter once,
  and normalize each boolean once after non-boolean validation succeeds.
- Simplify dialect conflict checks, registry listing, and field-limit argument
  handling; `field_size_limit(new_limit=...)` now matches CPython.
- Remove the reader exhaustion latch, validate text before advancing
  `line_num`, simplify field conversion, and cache hot dialect/helper lookups.
- Remove dead writer arguments and the prepared-field forwarding helper while
  preserving empty-field lookahead and 64-character streaming chunks.

## Optional Sniffer Implementation

- Replace the stateful physical-line iterator class with a lazy generator.
- Use `complex()` for target numeric classification and `float()` as the
  fallback on minimal builds without complex-number support.
- Use C-backed string counting and list mode selection, inline single-use line
  helpers, and simplify delimiter threshold and ranking calculations.
- Retain the four quote families, doubled-quote scan, candidate ordering, and
  1024-character, 64-line, and 21-header-row limits.
- Continue avoiding regular expressions, whole-sample line lists, and
  CPython's large frequency dictionaries.

## Measurements

Measured with `mpy-cross` 1.28.0rc0.post2:

| Artifact | Before | After | Reduction |
| --- | ---: | ---: | ---: |
| Core source | 30,410 B | 29,722 B | 2.3% |
| Sniffer source | 21,632 B | 17,330 B | 19.9% |
| Full source | 52,042 B | 47,052 B | 9.6% |
| Core default `.mpy` | 8,274 B | 7,910 B | 4.4% |
| Sniffer default `.mpy` | 4,853 B | 3,964 B | 18.3% |
| Full default `.mpy` | 13,127 B | 11,874 B | 9.5% |
| Core `-O3` `.mpy` | 7,486 B | 7,127 B | 4.8% |
| Sniffer `-O3` `.mpy` | 4,273 B | 3,509 B | 17.9% |
| Full `-O3` `.mpy` | 11,759 B | 10,636 B | 9.6% |

Equal-path locked-runtime probes reduced source-import heap from 28,224 to
26,240 bytes and `-O3` import heap from 25,824 to 24,128 bytes. Alternating
median benchmarks improved reader time by 15%, writer time by 47%, consistent
Sniffer time by 44%, and ambiguous Sniffer time by 48%.

## Tests and Verification

- Extend four existing native tests without adding, removing, or renaming test
  identities. Cover getter and boolean evaluation order, keyword field limits,
  reader recovery, resumable iterators, lazy physical lines, numeric headers,
  CRLF handling, mode ties, and delimiter filters.
- Keep `test/test_csv.py` and all CPython reference snapshots byte-for-byte
  unchanged.
- Require 134 CPython-derived tests with 14 skips, 17 native tests, one lazy
  import test, and 152 aggregate tests with 14 skips and no failures or errors.
- Pass the isolated core-only profile and the complete suite against a
  temporary package containing only the release `-O3` `.mpy` artifacts.
- Preserve results across deterministic old/new Sniffer cases and generated
  reader, writer, and Sniffer differential probes; match CPython 3.14.6 for
  unambiguous Sniffer cases.
- Require `git diff --check` and no generated artifacts in the repository.

## Assumptions and Exclusions

- Pico 2 W remains the primary target, and balanced flash, heap, speed, and
  readability take precedence over source minification.
- `-O3` is recommended only for releases that can omit assertions and source
  line tables; MicroPython discards docstrings independently.
- Dictionary APIs remain in core. A native C module, additional optional
  modules, compact dialect-descriptor changes, quote-scanner consolidation,
  and delimiter-candidate caps remain separate work.
