# MicroPython CSV

A small, dependency-free CSV reader and writer for memory-constrained
MicroPython systems. Its core behavior follows [CPython's `csv` module][csv]
and [RFC 4180][rfc4180], while deliberately providing a smaller API.

## Usage

Read rows lazily from a text stream:

```python
import csv

with open("people.csv", "r") as source:
    for row in csv.reader(source):
        print(row)
```

Write rows to a text stream. The default `excel` dialect uses commas and CRLF
record terminators:

```python
import csv

with open("people.csv", "w") as destination:
    rows = csv.writer(destination)
    rows.writerow(("name", "city"))
    rows.writerows((("Ada", "London"), ("Guido", "Amsterdam")))
```

Read and write dictionaries without loading the complete file. When
`fieldnames` is omitted, `DictReader` takes column names lazily from the first
record:

```python
with open("people.csv", "r") as source:
    for person in csv.DictReader(source):
        print(person["name"], person["city"])

with open("people.csv", "w") as destination:
    people = csv.DictWriter(destination, ("name", "city"))
    people.writeheader()
    people.writerow({"name": "Ada", "city": "London"})
```

Dialect settings can be overridden when constructing a reader or writer:

```python
with open("readings.txt", "r") as source:
    rows = csv.reader(source, delimiter=";", quotechar="'")
    for row in rows:
        print(row)
```

The built-in dialect names are `"excel"`, `"excel-tab"`, and `"unix"`. The
Unix dialect uses `\n` record terminators and quotes every field. A `Dialect`
class or instance can also be supplied. Supported formatting parameters are
`delimiter`, `quotechar`, `escapechar`, `doublequote`, `skipinitialspace`,
`lineterminator`, `quoting`, and `strict`. Passing `dialect=None` selects the
Excel defaults.

For direct `reader()`, `writer()`, and `register_dialect()` calls, omitting the
source dialect or passing `dialect=None` supplies Excel values as defaults
rather than as an explicit source dialect. These values come from a private
canonical snapshot, so replacing or unregistering the `"excel"` registry entry
does not affect implicit calls. If `quotechar=None` is then supplied without an
explicit `quoting` value, quoting is inferred as `QUOTE_NONE`. An explicit
dialect's quoting value takes precedence: for example, passing the registered
`"excel"` dialect with `quotechar=None` remains invalid unless
`quoting=QUOTE_NONE` is also supplied. `DictReader` and `DictWriter` use the
explicit, registry-backed `"excel"` dialect by default.

Register a reusable named dialect with `register_dialect()` and pass its name
to `reader()` or `writer()`:

```python
csv.register_dialect("pipes", delimiter="|", lineterminator="\n")

with open("readings.txt", "r") as source:
    for row in csv.reader(source, "pipes"):
        print(row)
```

## Supported API

- `reader(csvfile, dialect="excel", **fmtparams)` returns an iterator of field
  lists and exposes `dialect` and the physical-input `line_num`. With
  `QUOTE_NONNUMERIC`, unquoted fields are converted to `float`. With
  `QUOTE_STRINGS`, nonempty unquoted fields are converted to `float` and empty
  unquoted fields become `None`. With `QUOTE_NOTNULL`, empty unquoted fields
  become `None` while other fields remain strings. Synchronously reentering the
  same reader raises `csv.Error` without consuming more input.
- `writer(csvfile, dialect="excel", **fmtparams)` provides `writerow()` and
  `writerows()`. It writes `None` as an empty field and applies `str()` to
  non-string values. `QUOTE_STRINGS` selects strings for unconditional quoting;
  `QUOTE_NOTNULL` selects every value except `None`. Delimiters, quotes, and
  line-ending characters still trigger normal structural quoting. Passing a
  non-iterable row to `writerow()` raises `csv.Error`; errors raised after row
  iteration begins continue to propagate unchanged.
- `DictReader(csvfile, fieldnames=None, restkey=None, restval=None,
  dialect="excel", **fmtparams)` returns rows as dictionaries. Without
  `fieldnames`, the first record supplies the keys. Extra columns are collected
  under `restkey`; missing columns use `restval`. It exposes `fieldnames`,
  `restkey`, `restval`, `dialect`, and physical-input `line_num`.
- `DictWriter(csvfile, fieldnames, restval="", extrasaction="raise",
  dialect="excel", **fmtparams)` writes dictionary rows in `fieldnames` order.
  Missing keys use `restval`; unexpected keys raise an error unless
  `extrasaction="ignore"`. It provides `writeheader()`, `writerow()`, and
  `writerows()` and exposes its constructor settings.
- `register_dialect(name, dialect="excel", **fmtparams)` validates and stores
  an immutable snapshot under `name`. Formatting parameters override values
  inherited from the supplied dialect. Snapshots reject normal assignment or
  deletion of dialect fields, their backing values, and arbitrary attributes.
- `unregister_dialect(name)` removes a registered name. `get_dialect(name)`
  returns its immutable snapshot, and `list_dialects()` returns a fresh list of
  the currently registered names.
- `Sniffer().sniff(sample, delimiters=None)` heuristically infers a dialect
  from a text sample, optionally restricting the delimiter candidates.
  `Sniffer().has_header(sample)` heuristically determines whether the first
  record contains column names. `Sniffer` is an optional component that is
  loaded on first access.
- `Dialect`, `excel`, `excel_tab`, `unix_dialect`, and `Error`. The built-in
  classes are available through the registered names `"excel"`, `"excel-tab"`,
  and `"unix"`.
- `QUOTE_MINIMAL`, `QUOTE_ALL`, `QUOTE_NONNUMERIC`, `QUOTE_NONE`,
  `QUOTE_STRINGS`, and `QUOTE_NOTNULL`.
- `field_size_limit()` reads or changes the maximum field length. The default
  is 1024 characters; setting a nonnegative limit, positionally or through
  `new_limit=`, returns the previous value.

## Core and optional Sniffer deployments

The package is split so applications that only read or write CSV files do not
need to install or load the comparatively large dialect-detection code:

| Profile | Files installed | Public functionality |
| --- | --- | --- |
| Core | `csv/__init__.py` | Readers, writers, dictionary APIs, dialects, registry, constants, and field limits |
| Full | Core plus `csv/_sniffer.py` | Core functionality plus `Sniffer` |

For a source deployment, copy the selected files into `/lib/csv/` on the
board. For a frozen firmware build, include the same selected file set in the
firmware manifest. A core-only installation deliberately raises `ImportError`
when `csv.Sniffer` is accessed because `_sniffer.py` is absent.

In a full installation, `import csv` loads only the core. The first access to
`csv.Sniffer`, including `from csv import Sniffer`, imports `_sniffer.py` and
caches the real class on the `csv` module. Subsequent access returns the same
class without another import. Installing both files consumes flash for both;
the lazy import saves runtime heap until Sniffer is actually requested.

Current raw source sizes should be compared separately from precompiled size
and runtime heap use. `.mpy` size depends on the matching `mpy-cross` version,
while heap use depends on the board firmware and enabled features. Measure a
freshly reset Pico 2 W with the production firmware before selecting a
deployment profile:

```python
import gc

gc.collect()
before_csv = gc.mem_free()
import csv
gc.collect()
after_csv = gc.mem_free()

csv.Sniffer
gc.collect()
after_sniffer = gc.mem_free()

print("CSV core import:", before_csv - after_csv, "bytes")
print("Sniffer activation:", after_csv - after_sniffer, "bytes")
```

The raw UTF-8 source and precompiled artifact sizes after the split are
recorded below. Keep target-heap measurements separate rather than treating
file size as a proxy for runtime allocation:

| Measurement | Core | Optional Sniffer | Full |
| --- | ---: | ---: | ---: |
| Raw source | 29,781 bytes | 17,330 bytes | 47,111 bytes |
| Default `.mpy` | 7,897 bytes | 3,964 bytes | 11,861 bytes |
| Release `-O3` `.mpy` | 7,112 bytes | 3,509 bytes | 10,621 bytes |
| Fresh-import heap | `before_csv - after_csv` | `after_csv - after_sniffer` | Sum of both deltas |

The `.mpy` sizes were measured with `mpy-cross` 1.28.0rc0.post2, which
reports MicroPython 1.28.0-preview and emits `.mpy` v6.3. Generated artifacts
were removed after measurement. `-O3` omits assertions and source-line tables,
so it is intended for size-focused release builds whose tracebacks do not need
line numbers. MicroPython discards docstrings independently of this setting.

In equal-path fresh-process measurements on the locked desktop runtime, the
refactor reduced source-import heap from 20,384 to 20,000 bytes for core and
from 7,840 to 6,240 additional bytes for `Sniffer`. With `-O3` artifacts, core
fell from 17,408 to 16,928 bytes and Sniffer activation from 8,416 to 7,200
bytes. These measurements verify the direction of the change but are not Pico
2 W memory budgets. Measure the production board and firmware with the probe
above.

Exact heap thresholds are intentionally not specified: the Pico 2 W's 520
KiB SRAM is shared with the runtime, stacks, static data, and wireless buffers,
and is not all available to the Python heap.

## Memory and compatibility

All readers and writers operate incrementally. `DictReader` retains its header
and only the current row while consuming the input lazily; it does not load the
complete file. The underlying reader retains only the current physical input
line, field, and result row. Writers emit chunks of at most 64 characters
instead of constructing a complete encoded record. A returned row and its
dictionary must still fit in RAM, and fields longer than the configured limit
are rejected. See MicroPython's [constrained-memory guidance][constrained] for
additional deployment techniques.

When a row needs one sink callback, `writerow()` returns the exact object from
`write()`, including for an empty encoded record passed as `write("")`. For a
row streamed through multiple callbacks, integer results are summed; the final
result is `None` if any callback returns a non-integer. A sink callback may
synchronously call `writerow()` on the same writer, and the inner and outer
return values remain independent. Streamed output can interleave at callback
boundaries, and a sink error can leave chunks emitted before the failure.

The dialect registry is process-local and retains one reference per registered
name to a fixed-size immutable snapshot; snapshots can be shared. Registry
storage therefore grows linearly with the number of names retained and is
released when a name is unregistered. A single fixed-size canonical Excel
snapshot is retained for implicit defaults independently of the mutable
registry. Implicit calls reuse it rather than allocating a new snapshot each
time, and the initial `"excel"` registration shares it.

When the optional component is installed, `Sniffer` analyzes at most the first
1024 characters and first 64 physical lines of a sample, whichever limit is
reached first. Its delimiter and quote inference uses bounded auxiliary
workspace rather than retaining the complete sample or a table proportional
to its length. `has_header()` examines at most 21 records after the possible
header. Both methods are heuristics and can produce different results when
decisive evidence lies outside these bounds, or can return false positives or
negatives for ambiguous data. Header inference uses `complex()` for CPython-
compatible numeric classification on the Pico 2 W and falls back to `float()`
on minimal MicroPython builds without complex-number support.

On especially small targets, precompile the package to `.mpy` or freeze it into
the firmware so its bytecode can be loaded with less heap pressure.

Inputs and outputs must be **text** streams. Encoding and decoding are the
caller's responsibility.

Reader reentrancy protection prevents nested `next()` calls on the same reader
from corrupting parser state. It does not provide synchronization between
threads or execution contexts.

Exception-message compatibility is pinned to the stable equality, substring,
and structured-content checks in the bundled CPython 3.14.6 CSV test suite.
Messages produced by MicroPython argument binding, propagated user callbacks,
and project-only validation remain outside this compatibility guarantee.

| Feature | Status |
| --- | --- |
| RFC 4180 records, quoted fields, doubled quotes, multiline fields | Supported |
| Custom delimiters, quoting, escaping, and strict parsing | Supported |
| `DictReader` and `DictWriter` | Supported |
| `QUOTE_STRINGS` and `QUOTE_NOTNULL` | Supported |
| Dialect registration and immutable named snapshots | Supported |
| `unix_dialect` and the `"unix"` registered name | Supported |
| `Sniffer.sniff()` and `Sniffer.has_header()` | Optional; supported with bounded analysis |
| Dialect copy and pickle behavior | Not included |
| CPython 3.14.6 exception text asserted by the bundled suite | Supported |
| Other exception wording and edge cases | Not guaranteed |

## Tests

The test suite requires MicroPython-lib's `unittest` and `itertools` modules to
be installed in the MicroPython environment and importable as `unittest` and
`itertools`. The suite has been tested with MicroPython-lib `itertools` 0.2.3;
a firmware-provided implementation is also suitable when it provides a lazy,
compatible `itertools.chain()`. These are external, test-only prerequisites and
are not vendored by this project.

The CPython-derived suite installs a test-only `assertRaisesRegex` fallback
when MicroPython-lib's `unittest.TestCase` does not provide one. It uses the
firmware `re` module and therefore supports [MicroPython 1.28's documented
regular-expression subset][micropython-re] rather than every CPython
expression. This adds no runtime dependency or allocation cost to the `csv`
package itself.

Run all tests from the project root:

```sh
micropython run_tests.py
```

The runner discovers both `.py` and `.mpy` test modules. It imports, runs, and
unloads one module at a time, then performs garbage collection before loading
the next module. This avoids reading a complete test file into a temporary
string and prevents all test-module namespaces from remaining live for the
entire run.

If compiling the source modules still exceeds the available heap on a Pico 2
W, precompile the large modules to [`.mpy` files][mpyfiles] with an `mpy-cross`
version matching the board's MicroPython firmware:

```sh
mpy-cross -O3 csv/__init__.py
mpy-cross -O3 csv/_sniffer.py
mpy-cross test/test_00_csv_lazy_import.py
mpy-cross test/csv_test_helpers.py
mpy-cross test/test_csv.py
mpy-cross test/test_csv_extra.py
```

Use the default optimization level instead when deployed tracebacks must retain
source line numbers.

For a core deployment, copy only `csv/__init__.mpy`; for a full deployment,
also copy `csv/_sniffer.mpy`. Copy test modules only when running the suite on
the board. Keep the same `csv/` and `test/` locations and include
`run_tests.py` when testing. Omit the corresponding `.py` files from the board:
when both forms are present, MicroPython imports the `.py` source in preference
to the precompiled `.mpy` module. Generated `.mpy` files are
firmware-version-specific deployment artifacts and are not committed here.

[csv]: https://docs.python.org/3/library/csv.html
[rfc4180]: https://datatracker.ietf.org/doc/html/rfc4180
[constrained]: https://docs.micropython.org/en/v1.28.0/reference/constrained.html
[mpyfiles]: https://docs.micropython.org/en/v1.28.0/reference/mpyfiles.html
[micropython-re]: https://docs.micropython.org/en/v1.28.0/library/re.html
