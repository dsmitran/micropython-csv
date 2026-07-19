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

The built-in dialect names are `"excel"` and `"excel-tab"`. A `Dialect`
class or instance can also be supplied. Supported formatting parameters are
`delimiter`, `quotechar`, `escapechar`, `doublequote`, `skipinitialspace`,
`lineterminator`, `quoting`, and `strict`.

## Supported API

- `reader(csvfile, dialect="excel", **fmtparams)` returns an iterator of field
  lists and exposes `dialect` and the physical-input `line_num`. With
  `QUOTE_NONNUMERIC`, unquoted fields are converted to `float`. With
  `QUOTE_STRINGS`, nonempty unquoted fields are converted to `float` and empty
  unquoted fields become `None`. With `QUOTE_NOTNULL`, empty unquoted fields
  become `None` while other fields remain strings.
- `writer(csvfile, dialect="excel", **fmtparams)` provides `writerow()` and
  `writerows()`. It writes `None` as an empty field and applies `str()` to
  non-string values. `QUOTE_STRINGS` selects strings for unconditional quoting;
  `QUOTE_NOTNULL` selects every value except `None`. Delimiters, quotes, and
  line-ending characters still trigger normal structural quoting.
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
- `Dialect`, `excel`, `excel_tab`, and `Error`.
- `QUOTE_MINIMAL`, `QUOTE_ALL`, `QUOTE_NONNUMERIC`, `QUOTE_NONE`,
  `QUOTE_STRINGS`, and `QUOTE_NOTNULL`.
- `field_size_limit()` reads or changes the maximum field length. The default
  is 1024 characters; setting a nonnegative limit returns the previous value.

## Memory and compatibility

All readers and writers operate incrementally. `DictReader` retains its header
and only the current row while consuming the input lazily; it does not load the
complete file. The underlying reader retains only the current physical input
line, field, and result row. Writers emit chunks of at most 64 characters
instead of constructing a complete encoded record. A returned row and its
dictionary must still fit in RAM, and fields longer than the configured limit
are rejected. See MicroPython's [constrained-memory guidance][constrained] for
additional deployment techniques.
On especially small targets, precompile the package to `.mpy` or freeze it into
the firmware so its bytecode can be loaded with less heap pressure.

Inputs and outputs must be **text** streams. Encoding and decoding are the
caller's responsibility.

| Feature | Status |
| --- | --- |
| RFC 4180 records, quoted fields, doubled quotes, multiline fields | Supported |
| Custom delimiters, quoting, escaping, and strict parsing | Supported |
| `DictReader` and `DictWriter` | Supported |
| `QUOTE_STRINGS` and `QUOTE_NOTNULL` | Supported |
| Dialect registration functions and `Sniffer` | Not included |
| `unix_dialect` | Not included |
| Exact CPython exception wording and every edge case | Not guaranteed |

## Tests

The test suite requires MicroPython-lib's `unittest` module to be installed in
the MicroPython environment and importable as `unittest`. It is an external,
test-only prerequisite and is not vendored by this project.

Run all tests from the project root:

```sh
micropython run_tests.py
```

[csv]: https://docs.python.org/3/library/csv.html
[rfc4180]: https://datatracker.ietf.org/doc/html/rfc4180
[constrained]: https://docs.micropython.org/en/v1.28.0/reference/constrained.html
