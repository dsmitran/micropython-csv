"""MicroPython-compatible helpers for the CPython-derived CSV tests."""

from io import StringIO


class _AssertRaisesRegexContext:
    def __init__(self, test_case, expected, expected_regex):
        self.exception = None
        self._test_case = test_case
        self._expected = expected
        self._pattern = expected_regex
        self._msg = None

        if hasattr(expected_regex, "search"):
            self._regex = expected_regex
        else:
            import re

            self._regex = re.compile(expected_regex)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        test_case = self._test_case
        expected = self._expected
        pattern = self._pattern
        regex = self._regex
        msg = self._msg

        try:
            if exc_type is None:
                test_case.fail(msg if msg is not None else
                               "%r not raised" % expected)

            if not isinstance(exc_value, expected):
                return False

            self.exception = exc_value
            exception_text = str(exc_value)
            if regex.search(exception_text) is None:
                if msg is None:
                    msg = "%r does not match %r" % (
                        pattern,
                        exception_text,
                    )
                test_case.fail(msg)
            return True
        finally:
            # Keep only the captured exception after the assertion completes.
            self._test_case = None
            self._expected = None
            self._pattern = None
            self._regex = None
            self._msg = None


def assertRaisesRegex(self, expected, expected_regex, *args, **kwargs):
    """MicroPython-compatible fallback for ``assertRaisesRegex``."""
    context = _AssertRaisesRegexContext(self, expected, expected_regex)

    if not args:
        context._msg = kwargs.pop("msg", None)
        if kwargs:
            name = next(iter(kwargs))
            raise TypeError("unexpected keyword argument: " + name)
        return context

    callable_object = args[0]
    with context:
        callable_object(*args[1:], **kwargs)


def install_assert_raises_regex(test_case_class):
    """Install the fallback without replacing a native implementation."""
    if not hasattr(test_case_class, "assertRaisesRegex"):
        test_case_class.assertRaisesRegex = assertRaisesRegex


def TemporaryFile(*args, **kwargs):
    """Return an in-memory text stream in place of ``tempfile``."""
    return StringIO()


def permutations(values):
    """Yield permutations without retaining the complete result set."""
    values = list(values)
    counters = [0] * len(values)
    yield tuple(values)
    index = 0
    while index < len(values):
        if counters[index] < index:
            if index % 2 == 0:
                swap_index = 0
            else:
                swap_index = counters[index]
            values[swap_index], values[index] = (
                values[index], values[swap_index]
            )
            yield tuple(values)
            counters[index] += 1
            index = 0
        else:
            counters[index] = 0
            index += 1


# MicroPython dictionaries preserve insertion order, and OrderedDict may be
# unavailable in constrained builds.
OrderedDict = dict
