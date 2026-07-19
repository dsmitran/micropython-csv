"""Minimal test runner for MicroPython.

Run this file from the project root with ``micropython run_tests.py``.
"""

import os
import sys


TEST_DIRECTORY = "test"
TEST_FILE_PREFIX = "test_"


def test_files():
    files = []
    for filename in os.listdir(TEST_DIRECTORY):
        if filename.startswith(TEST_FILE_PREFIX) and filename.endswith(".py"):
            files.append(TEST_DIRECTORY + "/" + filename)
    files.sort()
    return files


def load_tests(path):
    namespace = {
        "__file__": path,
        "__name__": "__test__",
    }
    with open(path, "r") as test_file:
        exec(test_file.read(), namespace)

    names = []
    for name in namespace:
        if name.startswith(TEST_FILE_PREFIX) and callable(namespace[name]):
            names.append(name)
    names.sort()
    return namespace, names


def main():
    # Make project packages importable when tests live in a subdirectory.
    if "." not in sys.path:
        sys.path.insert(0, ".")

    total = 0
    failures = 0

    for path in test_files():
        try:
            namespace, names = load_tests(path)
        except Exception as error:
            failures += 1
            print("FAIL", path, "(loading)")
            sys.print_exception(error)
            continue

        for name in names:
            total += 1
            try:
                namespace[name]()
                print("PASS", path, name)
            except Exception as error:
                failures += 1
                print("FAIL", path, name)
                sys.print_exception(error)

    print("Ran", total, "test(s);", failures, "failure(s)")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
