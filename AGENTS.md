# Project instructions

- This is a MicroPython project. Target the MicroPython runtime and use only MicroPython-compatible language features, standard-library modules, and dependencies unless the user explicitly requests otherwise.

## Plan Records

- After implementing a user-approved plan, save that plan as its own Markdown
  file in `plans\` and update `plans\README.md` with the new entry. Use the
  next numeric prefix and a short descriptive filename.

## CPython-Derived Tests

- `test/test_csv.py` is derived from CPython's `Lib/test/test_csv.py`. Do not
  add or remove test cases in this file. Keep unsupported test cases present
  and mark them as skipped instead.

## Commit Messages

- When creating a commit message, end it with an AI disclosure using one of
  these exact forms:
  - `AI-assisted: no.`
  - `AI-assisted: yes — model: <exact model identifier>; settings: <known
    generation settings or "not available">.`
- Include settings such as reasoning effort or service tier when they are
  known. Never guess a model identifier or setting.
