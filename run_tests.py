"""MicroPython ``unittest`` runner.

Run this file from the project root with ``micropython run_tests.py``.
"""

import os
import sys
import unittest


TEST_DIRECTORY = "test"
TEST_FILE_PREFIX = "test_"


def test_files():
    files = []
    for filename in os.listdir(TEST_DIRECTORY):
        if filename.startswith(TEST_FILE_PREFIX) and filename.endswith(".py"):
            files.append(TEST_DIRECTORY + "/" + filename)
    files.sort()
    return files


def load_test_namespace(path):
    module_name = "__tests__." + path[len(TEST_DIRECTORY) + 1 : -3]
    namespace = {
        "__file__": path,
        "__name__": module_name,
    }
    with open(path, "r") as test_file:
        exec(test_file.read(), namespace)
    return module_name, namespace


def is_local_test_case(candidate, module_name):
    try:
        return (
            isinstance(candidate, type)
            and candidate is not unittest.TestCase
            and issubclass(candidate, unittest.TestCase)
            and getattr(candidate, "__module__", None) == module_name
        )
    except TypeError:
        return False


def was_seen(candidate, seen):
    for previous in seen:
        if candidate is previous:
            return True
    return False


def add_namespace_tests(suite, module_name, namespace, seen_classes):
    names = list(namespace)
    names.sort()

    for name in names:
        candidate = namespace[name]
        if is_local_test_case(candidate, module_name):
            if not was_seen(candidate, seen_classes):
                suite.addTest(candidate)
                seen_classes.append(candidate)
        elif (
            name.startswith(TEST_FILE_PREFIX)
            and not isinstance(candidate, type)
            and callable(candidate)
        ):
            # MicroPython-lib unittest can run top-level test functions too.
            suite.addTest(candidate)


def build_suite():
    suite = unittest.TestSuite("csv")
    seen_classes = []
    for path in test_files():
        module_name, namespace = load_test_namespace(path)
        add_namespace_tests(suite, module_name, namespace, seen_classes)
    return suite


def main():
    # Make project packages importable when tests live in a subdirectory.
    if "." not in sys.path:
        sys.path.insert(0, ".")

    result = unittest.TextTestRunner().run(build_suite())
    if not result.wasSuccessful():
        raise SystemExit(1)
    return result


if __name__ == "__main__":
    main()
