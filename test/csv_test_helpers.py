"""MicroPython-compatible helpers for the CPython-derived CSV tests."""

from io import StringIO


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
