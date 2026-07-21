"""Verify that the optional CSV Sniffer is imported only on demand."""

import sys

if "." not in sys.path:
    sys.path.insert(0, ".")

import unittest


class TestCsvLazyImport(unittest.TestCase):
    def test_sniffer_is_loaded_and_cached_on_first_access(self):
        for module_name in ("csv._sniffer", "csv"):
            if module_name in sys.modules:
                del sys.modules[module_name]

        import csv

        self.assertTrue("csv._sniffer" not in sys.modules)

        sniffer = csv.Sniffer
        self.assertTrue("csv._sniffer" in sys.modules)

        loaded_modules = []
        for module_name in sys.modules:
            if module_name.startswith("csv."):
                loaded_modules.append(module_name)
        self.assertEqual(loaded_modules, ["csv._sniffer"])

        self.assertIs(csv.Sniffer, sniffer)

        from csv import Sniffer

        self.assertIs(Sniffer, sniffer)
        module_name = getattr(Sniffer, "__module__", None)
        if module_name is not None:
            self.assertEqual(module_name, "csv")
        self.assertRaises(
            AttributeError,
            lambda: getattr(csv, "attribute_that_does_not_exist"),
        )


if __name__ == "__main__":
    result = unittest.main()
    if not result.wasSuccessful():
        raise SystemExit(1)
