"""Memory-conscious MicroPython ``unittest`` runner.

Run this file from the project root with ``micropython run_tests.py``.
"""

import gc
import os
import sys
import unittest


TEST_DIRECTORY = "test"
TEST_FILE_PREFIX = "test_"
TEST_FILE_SUFFIXES = (".py", ".mpy")


def test_modules():
    modules = []
    for filename in os.listdir(TEST_DIRECTORY):
        if not filename.startswith(TEST_FILE_PREFIX):
            continue
        for suffix in TEST_FILE_SUFFIXES:
            if filename.endswith(suffix):
                module_name = filename[: -len(suffix)]
                if module_name not in modules:
                    modules.append(module_name)
                break
    modules.sort()
    return modules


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


def add_module_tests(suite, module_name, module):
    names = dir(module)
    names.sort()
    seen_classes = []

    for name in names:
        candidate = getattr(module, name)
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


def print_exception(exception):
    printer = getattr(sys, "print_exception", None)
    if printer is None:
        print(exception)
    else:
        printer(exception)


def run_test_module(module_name):
    module = None
    suite = None
    result = None
    errors_printed = False

    gc.collect()
    try:
        if module_name in sys.modules:
            del sys.modules[module_name]

        module = __import__(module_name)
        suite = unittest.TestSuite(module_name)
        add_module_tests(suite, module_name, module)

        result = unittest.TestResult()
        suite.run(result)
        errors_printed = True
        result.printErrors()
        return (
            result.testsRun,
            result.failuresNum,
            result.errorsNum,
            result.skippedNum,
        )
    except Exception as exception:
        tests_run = 0
        failures = 0
        errors = 1
        skipped = 0
        if result is not None:
            if not errors_printed:
                errors_printed = True
                try:
                    result.printErrors()
                except Exception as reporting_exception:
                    print("ERROR reporting test module:", module_name)
                    print_exception(reporting_exception)
                    errors += 1
            tests_run = result.testsRun
            failures = result.failuresNum
            errors += result.errorsNum
            skipped = result.skippedNum

        print("ERROR loading or running test module:", module_name)
        print_exception(exception)
        return tests_run, failures, errors, skipped
    finally:
        if module_name in sys.modules:
            del sys.modules[module_name]
        module = None
        suite = None
        result = None
        gc.collect()


def add_counts(result, counts):
    result.testsRun += counts[0]
    result.failuresNum += counts[1]
    result.errorsNum += counts[2]
    result.skippedNum += counts[3]


def print_summary(result):
    print("----------------------------------------------------------------------")
    print("Ran %d tests\n" % result.testsRun)
    if result.failuresNum > 0 or result.errorsNum > 0:
        print(
            "FAILED (failures=%d, errors=%d)"
            % (result.failuresNum, result.errorsNum)
        )
    else:
        message = "OK"
        if result.skippedNum > 0:
            message += " (skipped=%d)" % result.skippedNum
        print(message)


def main():
    # Make project and test modules importable from the project root.
    if "." not in sys.path:
        sys.path.insert(0, ".")
    if TEST_DIRECTORY not in sys.path:
        sys.path.insert(0, TEST_DIRECTORY)

    result = unittest.TestResult()
    for module_name in test_modules():
        add_counts(result, run_test_module(module_name))

    print_summary(result)
    return result


if __name__ == "__main__":
    test_result = main()
    if not test_result.wasSuccessful():
        raise SystemExit(1)
