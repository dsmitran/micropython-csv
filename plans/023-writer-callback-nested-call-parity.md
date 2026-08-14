# 023 — Writer Callback and Nested-Call Parity

Status: Implemented  
Completed: 2026-07-21

## Summary

Align writer callback behavior with CPython while retaining bounded
64-character streaming. Preserve exact sink return values for single-callback
rows, invoke the sink for empty encoded records, and isolate outer return
accounting when the sink synchronously reenters the same writer.

## Implementation

- Replace the separate write total and result-known fields with one result
  accumulator and a private unset sentinel.
- Preserve the first callback result verbatim. Sum multiple callback results
  only while every accumulated result is an integer; otherwise return `None`.
- Call `write("")` exactly once for an empty encoded record, without emitting a
  redundant empty callback after an exact 64-character chunk.
- Capture the outer accumulator before invoking the sink so a nested
  `writerow()` cannot overwrite it, and release retained callback results on
  return or failure.
- Preserve bounded streaming, partial-output behavior, and chunk-boundary
  interleaving for callback-triggered nested writes.

## Tests and Documentation

- Extend the existing native writer return/error test without changing the
  test inventory.
- Cover exact arbitrary, boolean, string, integer, and `None` callback results;
  empty output; exact chunk boundaries; integer aggregation; and mixed-result
  fallback.
- Cover isolated inner and outer return values for single- and multi-chunk
  sink-triggered reentry, plus exception cleanup and writer reuse.
- Document one- and multi-callback return behavior, nested callbacks, and the
  existing partial-output boundary.
- Keep the CPython-derived suite and immutable reference snapshots unchanged.

## Size Measurements

Measured with `mpy-cross` 1.28.0rc0.post2 against the plan 022 baseline:

| Artifact | Before | After | Change |
| --- | ---: | ---: | ---: |
| Core source | 29,722 B | 29,781 B | +59 B |
| Full source | 47,052 B | 47,111 B | +59 B |
| Core default `.mpy` | 7,910 B | 7,897 B | -13 B |
| Full default `.mpy` | 11,874 B | 11,861 B | -13 B |
| Core release `-O3` `.mpy` | 7,127 B | 7,112 B | -15 B |
| Full release `-O3` `.mpy` | 10,636 B | 10,621 B | -15 B |

The optional Sniffer is unchanged. Sharing one compact private unset sentinel
between argument defaults and writer accounting limits the source increase and
makes both bytecode profiles slightly smaller than the plan 022 baseline.

## Runtime Measurements

Equal-path fresh-process probes on the locked runtime measured source-import
heap at 19,936 bytes before and 19,904 bytes after the change. Creating one
writer fell from 256 to 224 additional bytes, so import plus one writer fell
from 20,192 to 20,128 bytes. After 500 rows, both versions retained the same
additional 224 bytes.

Five alternating benchmark rounds, each taking the median of seven 3,000-row
runs, had overall median times of 45,083 microseconds before and 43,022
microseconds after the change, an improvement of about 4.6%. These host
measurements validate the direction of the change but are not Pico 2 W heap or
timing guarantees.

## Verification

- The locked `jonnor-micropython==1.28.0.4` runtime passed 134 CPython-derived
  tests with 14 skips, 17 native tests, one lazy-import test, and all 152
  aggregate tests with 14 skips.
- The isolated core-only deployment profile passed while `csv.Sniffer`
  continued to raise `ImportError` when its optional module was absent.
- Single-callback return identity, empty output, and sink reentry matched the
  pinned CPython 3.14.6 behavior.
- Native tests verified the 64-character chunk maximum, independent nested
  results, cleanup after failure, and reuse. Repeated-use heap did not regress,
  and the writer benchmark improved.
- Matching-version default and release `-O3` artifacts produced the recorded
  sizes without leaving generated files in the repository.

## Assumptions

- Exact CPython return parity applies when a row needs one sink callback.
- Multi-callback aggregation remains a documented MicroPython streaming
  extension.
- Sink callback reentry does not imply thread safety or general writer
  reentrancy.
- No public API or package-version change is included.
