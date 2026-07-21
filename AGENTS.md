# Project instructions

- This is a MicroPython project. Target the MicroPython runtime and use only MicroPython-compatible language features, standard-library modules, and dependencies unless the user explicitly requests otherwise.

## Target Hardware

- Treat Raspberry Pi Pico 2 W as the target microcontroller unless the user
  explicitly selects another board. Before making decisions involving memory,
  storage, CPU architecture, I/O, networking, or runtime compatibility, read
  and follow `doc/PICO_2_W_HARDWARE.md`.
- Base resource decisions on MicroPython-usable capacity rather than raw
  hardware totals: 520 KiB SRAM is not all Python heap, and the standard
  MicroPython 1.28 build assigns 2.5 MiB of the 4 MiB flash to its filesystem.
- When official specifications conflict, prefer the board-specific datasheet
  and schematic, record the discrepancy, and do not guess.

## Plan Records

- After implementing a user-approved plan, save that plan as its own Markdown
  file in `plans\` and update `plans\README.md` with the new entry. Use the
  next numeric prefix and a short descriptive filename.

## CPython-Derived Tests

- `test/test_csv.py` is derived from CPython's `Lib/test/test_csv.py`. Do not
  add or remove test cases in this file. Keep unsupported test cases present
  and mark them as skipped instead.
- `reference/cpython-3.14.6/` contains immutable, byte-for-byte CPython 3.14.6
  snapshots of the Python API, C core, generated Clinic header, and upstream
  tests. Use them for implementation and test-source fidelity comparisons. Do
  not edit, remove, or include them in test discovery unless explicitly
  upgrading the CPython baseline.
- `reference/cpython-3.14.6/UPSTREAM.md` records the snapshot provenance and
  the post-3.14.6 upstream test cases retained in `test/test_csv.py`.

## Commit Messages

- When creating a commit message, end it with an AI disclosure using one of
  these exact forms:
  - `AI-assisted: no.`
  - `AI-assisted: yes — model: <exact model identifier>
