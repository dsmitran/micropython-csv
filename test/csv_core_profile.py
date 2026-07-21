"""Smoke test for a staged core-only CSV deployment.

Copy this file beside a ``csv`` directory containing only ``__init__.py`` or
``__init__.mpy``, then run ``micropython csv_core_profile.py``.
"""

import sys

if "." not in sys.path:
    sys.path.insert(0, ".")

import csv
import unittest


class _Sink:
    def __init__(self):
        self.parts = []

    def write(self, text):
        self.parts.append(text)
        return len(text)

    def value(self):
        return "".join(self.parts)


class TestCsvCoreProfile(unittest.TestCase):
    def test_core_profile(self):
        self.assertEqual(
            list(csv.reader(("name,value\r\n", "Ada,1\r\n"))),
            [["name", "value"], ["Ada", "1"]],
        )

        sink = _Sink()
        csv.writer(sink).writerow(("Ada", 1))
        self.assertEqual(sink.value(), "Ada,1\r\n")

        self.assertEqual(
            list(csv.DictReader(("name,value\r\n", "Ada,1\r\n"))),
            [{"name": "Ada", "value": "1"}],
        )

        sink = _Sink()
        rows = csv.DictWriter(sink, ("name", "value"))
        rows.writeheader()
        rows.writerow({"name": "Ada", "value": 1})
        self.assertEqual(sink.value(), "name,value\r\nAda,1\r\n")

        dialect = csv.get_dialect("excel")
        self.assertEqual(dialect.delimiter, ",")
        self.assertEqual(dialect.lineterminator, "\r\n")

        self.assertTrue("csv._sniffer" not in sys.modules)
        self.assertRaises(ImportError, lambda: getattr(csv, "Sniffer"))


if __name__ == "__main__":
    result = unittest.main()
    if not result.wasSuccessful():
        raise SystemExit(1)
