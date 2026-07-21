# CPython 3.14.6 CSV Reference

The Python API, C implementation, generated Clinic header, and upstream test
suite in this directory are immutable, byte-for-byte snapshots from CPython
3.14.6.

| Local file | CPython source | Git blob hash |
| --- | --- | --- |
| `csv.py` | `Lib/csv.py` | `0a627ba7a512fa8ab84dc9d442d5724bf2eaf9f2` |
| `_csv.c` | `Modules/_csv.c` | `fd681f81a3b1972e00958ecfac216f536cbf843b` |
| `clinic/_csv.c.h` | `Modules/clinic/_csv.c.h` | `b8dd8ac35fac599a6858e9692608ffde059959fe` |
| `test_csv.py` | `Lib/test/test_csv.py` | `a0a1e91777d89345d543b27ee23049162cf3a0a3` |

- Upstream tag: `v3.14.6`
- Upstream commit: `c63aec69bd59c55314c06c23f4c22c03de76fe45`
- Release date: 2026-06-10
- License: Python Software Foundation License, as distributed with CPython

## Adapted-suite additions

The MicroPython adaptation in `test/test_csv.py` retains six upstream test
methods added after CPython 3.14.6. They were present in the previous reference
snapshot from CPython commit `20b50f8ec4602fb108e029e6f84b2a19294a95d2`
and remain under the project's no-removal rule:

- `TestDialectValidity.test_dialect_getattr_non_attribute_error_propagates`
- `TestSniffer.test_guess_delimiter_crlf_not_chosen`
- `TestSniffer.test_zero_mode_tie_order_independence`
- `TestSniffer.test_zero_mode_tie_order_comma_first`
- `TestSniffer.test_zero_mode_tie_order_colon_first`
- `TestModule.test_deprecated__version__`

These additions do not change the contents or identity of the exact 3.14.6
reference files in this directory.
