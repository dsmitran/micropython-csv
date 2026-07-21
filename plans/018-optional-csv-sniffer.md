# 018 — Split CSV into Core and Optional Sniffer

Status: Implemented  
Completed: 2026-07-21

## Summary

Reduce the normal CSV footprint by moving `Sniffer` and its helpers out of
`csv/__init__.py`. Reader, writer, dictionary, dialect, registry, constant, and
field-limit behavior remains in the core module; dialect detection becomes an
optional, lazily loaded component.

| Deployment | Contents | Approximate source size |
| --- | --- | ---: |
| Core | Reader/writer, dictionary APIs, dialects, registry, constants | 30.2 KB |
| Sniffer extra | `Sniffer` and private helpers | 21.3 KB |
| Full | Core plus Sniffer | 51.5 KB |

## Implementation

- Move `Sniffer`, its three analysis limits, and every private Sniffer helper
  into `csv/_sniffer.py`.
- Resolve only the `Sniffer` module attribute lazily, cache the real class on
  first access, propagate `ImportError` when the optional file is absent, and
  raise `AttributeError` for unrelated names.
- Preserve `csv.Sniffer`, `from csv import Sniffer`, class identity, and the
  public `csv` module identity in full deployments.
- Keep the always-loaded core in `csv/__init__.py`; do not add another module
  object for reader, writer, dialect, or dictionary behavior.
- Leave `__all__`, wildcard-import parity, package manifests, and custom
  firmware builds without module-level `__getattr__` outside this change.

## Deployment and Documentation

- Define core and full manual source, precompiled, and frozen deployment
  profiles. Core installations omit `_sniffer`; full installations include it.
- Explain that splitting alone does not reduce full-install flash use, while
  lazy activation avoids Sniffer's runtime heap cost until first use.
- Record source, `.mpy`, and fresh-import heap as separate measurements because
  compiler version, firmware, and enabled wireless features affect the latter
  two.
- Do not add mip/component manifests or change `pyproject.toml`.

## Verification

- Keep all 134 CPython-derived test identities unchanged.
- Verify that importing `csv` does not load `csv._sniffer`, first access loads
  and caches the real class, direct and lazy imports agree, and unknown module
  attributes raise `AttributeError`.
- Verify an isolated core-only deployment retains reader, writer, dictionary,
  and dialect functionality while `csv.Sniffer` raises `ImportError`.
- Require 134 CPython-derived tests with 14 skips, 17 existing native tests,
  one new lazy-import test, and 152 aggregate tests with no failures or errors.
- Repeat the full and core-only checks with locked
  `jonnor-micropython==1.28.0.4`, measure `.mpy` output with a matching
  `mpy-cross`, collect fresh-reset Pico 2 W heap diagnostics, and pass
  `git diff --check` without changing `test/test_csv.py`.

Implemented measurements are 30,410 bytes of core source and 21,632 bytes of
optional source. `mpy-cross` 1.28.0rc0.post2, emitting `.mpy` v6.3, produced
8,274-byte and 4,853-byte artifacts respectively. The artifacts were removed
after measurement. A fresh locked desktop process used 20,288 bytes for the
core import and 7,840 more bytes for Sniffer activation, confirming that the
optional code is deferred. Pico 2 W heap values remain
production-firmware-specific and are collected with the documented
fresh-reset probe rather than inferred from the desktop runner.

## Assumptions

- Standard Pico 2 W firmware and the locked runtime support module-level
  `__getattr__`.
- Storage savings require omitting `_sniffer.py`; a full installation retains
  both files.
- Once loaded, the optional module and cached class remain live for the rest of
  the interpreter session.
- Exact heap-byte thresholds are firmware-specific and are not fixed by this
  project.
