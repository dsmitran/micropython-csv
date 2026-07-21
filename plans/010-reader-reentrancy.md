# 010 — Reader Reentrancy Protection

Status: Implemented
Completed: 2026-07-21

## Summary

Detect synchronous reentry into the same CSV reader and raise `csv.Error`
before the nested call can reset parser buffers or consume additional input.
No public symbols, buffering, or dependencies are added.

## Implementation

- Add one private `_reading` boolean to each reader.
- Reject an active reader at the start of `__next__` with
  `Error("iterator has already advanced the reader")`.
- Keep the flag active across the complete record parse and clear it through
  `finally` after success, exhaustion, parsing failures, or source-iterator
  exceptions.
- Reject reentry before resetting fields, advancing the source, changing
  `line_num`, or marking the reader exhausted. The rejected nested call does
  not clear the outer call's flag.
- Preserve streaming behavior and bounded memory, adding only one boolean per
  reader.

## Tests and Documentation

- Restore `Test_Csv.test_reader_reentrant_iterator` in the CPython-derived
  suite without adding, removing, or renaming test cases.
- Add native coverage for propagated and caught reentrancy errors, subsequent
  reader reuse, multiline records, preserved field contents and `line_num`,
  and no additional source consumption by the nested call.
- Document that synchronously reentering the same reader raises `csv.Error`
  and does not provide thread synchronization.

## Verification

- Require 15 native tests to pass.
- Require 134 CPython-derived tests with 14 skips to pass.
- Require 149 aggregate tests with 14 skips and zero failures or errors.
- Repeat all test commands using locked `jonnor-micropython==1.28.0.4` and
  require `git diff --check` to pass.

## Assumptions

- Reentrancy protection applies to synchronous nested calls on the same
  reader; it does not provide thread synchronization.
- Early rejection is intentionally stronger than CPython's post-callback
  sentinel: nested calls never consume another record.
- Exact exception text remains outside the tested compatibility contract.
- No runner change, package-version bump, or unrelated parser behavior change
  is included.
