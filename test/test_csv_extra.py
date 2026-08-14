"""Behavior tests for the small, pure-MicroPython csv package."""

import sys

if "." not in sys.path:
    sys.path.insert(0, ".")

import csv
import unittest


class _LineSource:
    """One-pass input iterator which records physical-line consumption."""

    def __init__(self, lines):
        self._lines = lines
        self._index = 0
        self.consumed = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._index >= len(self._lines):
            raise StopIteration
        line = self._lines[self._index]
        self._index += 1
        self.consumed += 1
        return line


class _RecordingSink:
    """Text sink returning the number of characters written."""

    def __init__(self, testcase):
        self._testcase = testcase
        self.calls = []

    def write(self, text):
        self._testcase.assertTrue(isinstance(text, str))
        self.calls.append(text)
        return len(text)

    def value(self):
        return "".join(self.calls)


class _NoneSink:
    def __init__(self):
        self.calls = []

    def write(self, text):
        self.calls.append(text)
        return None


class _MixedReturnSink(_RecordingSink):
    """Return None for one chunk and lengths for all other chunks."""

    def write(self, text):
        self.calls.append(text)
        if len(self.calls) == 2:
            return None
        return len(text)


class _ResultSink:
    """Text sink returning the same configured object for every call."""

    def __init__(self, result):
        self.result = result
        self.calls = []

    def write(self, text):
        self.calls.append(text)
        return self.result


class _FailThenReturnSink:
    """Fail on the second chunk, then return a configured object."""

    def __init__(self, result):
        self.result = result
        self.calls = []

    def write(self, text):
        self.calls.append(text)
        if len(self.calls) == 2:
            raise _WriteFailure("write failed")
        if len(self.calls) > 2:
            return self.result
        return len(text)


class _ReentrantSink:
    """Reenter the writer during its first outer write callback."""

    def __init__(
        self,
        outer_result,
        inner_result,
        outer_lengths=False,
        reenter_on=0,
    ):
        self.outer_result = outer_result
        self.inner_result = inner_result
        self.outer_lengths = outer_lengths
        self.reenter_on = reenter_on
        self.calls = []
        self.writer = None
        self.inner_write_result = None
        self._inside = False
        self._reentered = False
        self._outer_calls = 0

    def write(self, text):
        self.calls.append(text)
        if self._inside:
            return self.inner_result

        should_reenter = (
            not self._reentered and self._outer_calls == self.reenter_on
        )
        self._outer_calls += 1
        if should_reenter:
            self._reentered = True
            self._inside = True
            try:
                self.inner_write_result = self.writer.writerow(["inner"])
            finally:
                self._inside = False

        if self.outer_lengths:
            return len(text)
        return self.outer_result


class _WriteFailure(Exception):
    pass


class _FailingSink:
    def write(self, text):
        raise _WriteFailure("write failed")


class _Rows:
    """One-pass row iterator used to reject sequence-only implementations."""

    def __init__(self, testcase, sink):
        self._testcase = testcase
        self._index = 0
        self.consumed = 0
        self._sink = sink

    def __iter__(self):
        return self

    def __next__(self):
        rows = (("a", 1), ("b", 2))
        if self._index == 1:
            self._testcase.assertEqual(self._sink.value(), "a,1\r\n")
        elif self._index == 2:
            self._testcase.assertEqual(
                self._sink.value(), "a,1\r\nb,2\r\n"
            )
        if self._index >= len(rows):
            raise StopIteration
        row = rows[self._index]
        self._index += 1
        self.consumed += 1
        return row


class _DictRows:
    """One-pass dictionaries proving DictWriter.writerows stays lazy."""

    def __init__(self, testcase, sink):
        self._testcase = testcase
        self._index = 0
        self.consumed = 0
        self._sink = sink

    def __iter__(self):
        return self

    def __next__(self):
        rows = (
            {"name": "Ada", "value": 1},
            {"name": "Bob", "value": 2},
        )
        if self._index == 1:
            self._testcase.assertEqual(self._sink.value(), "Ada,1\r\n")
        elif self._index == 2:
            self._testcase.assertEqual(
                self._sink.value(), "Ada,1\r\nBob,2\r\n"
            )
        if self._index >= len(rows):
            raise StopIteration
        row = rows[self._index]
        self._index += 1
        self.consumed += 1
        return row


class _Fields:
    """One-pass row proving that a large first field is emitted eagerly."""

    def __init__(self, testcase, sink):
        self._testcase = testcase
        self._sink = sink
        self._index = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._index == 0:
            self._index = 1
            return "x" * 65
        if self._index == 1:
            self._testcase.assertEqual(self._sink.value(), "x" * 64)
            self._index = 2
            return "end"
        raise StopIteration


def _read(lines, dialect="excel", **fmtparams):
    return list(csv.reader(lines, dialect, **fmtparams))


class TestMicroPythonCsv(unittest.TestCase):
    def test_constants_and_builtin_dialects(self):
        self.assertEqual(csv.QUOTE_MINIMAL, 0)
        self.assertEqual(csv.QUOTE_ALL, 1)
        self.assertEqual(csv.QUOTE_NONNUMERIC, 2)
        self.assertEqual(csv.QUOTE_NONE, 3)
        self.assertEqual(csv.QUOTE_STRINGS, 4)
        self.assertEqual(csv.QUOTE_NOTNULL, 5)

        self.assertTrue(isinstance(csv.excel(), csv.Dialect))
        self.assertTrue(isinstance(csv.excel_tab(), csv.Dialect))
        self.assertTrue(isinstance(csv.unix_dialect(), csv.Dialect))
        self.assertEqual(csv.excel.delimiter, ",")
        self.assertEqual(csv.excel.quotechar, '"')
        self.assertIs(csv.excel.doublequote, True)
        self.assertIs(csv.excel.skipinitialspace, False)
        self.assertEqual(csv.excel.lineterminator, "\r\n")
        self.assertEqual(csv.excel.quoting, csv.QUOTE_MINIMAL)
        self.assertEqual(csv.excel_tab.delimiter, "\t")
        self.assertEqual(csv.unix_dialect.delimiter, ",")
        self.assertEqual(csv.unix_dialect.quotechar, '"')
        self.assertIs(csv.unix_dialect.doublequote, True)
        self.assertIs(csv.unix_dialect.skipinitialspace, False)
        self.assertEqual(csv.unix_dialect.lineterminator, "\n")
        self.assertEqual(csv.unix_dialect.quoting, csv.QUOTE_ALL)
        self.assertEqual(
            sorted(csv.list_dialects()), ["excel", "excel-tab", "unix"]
        )

    def test_dialect_registry_lifecycle_and_snapshots(self):
        class Semicolon(csv.excel):
            delimiter = ";"
            lineterminator = "\n"

        name = "micropython-test"
        self.assertRaises(csv.Error, csv.get_dialect, name)
        try:
            self.assertIsNone(csv.register_dialect(name, Semicolon))
            registered = csv.get_dialect(name)
            self.assertIs(registered, csv.get_dialect(name))
            self.assertIs(registered, csv.reader([], name).dialect)
            self.assertEqual(registered.delimiter, ";")
            self.assertEqual(registered.lineterminator, "\n")

            names = csv.list_dialects()
            names.remove(name)
            self.assertTrue(name in csv.list_dialects())

            Semicolon.delimiter = "|"
            self.assertEqual(registered.delimiter, ";")
            self.assertRaises(
                AttributeError, setattr, registered, "delimiter", "|"
            )
            self.assertRaises(
                AttributeError, delattr, registered, "delimiter"
            )

            sink = _RecordingSink(self)
            csv.writer(sink, name).writerow(["a", "b"])
            self.assertEqual(sink.value(), "a;b\n")
            self.assertEqual(_read(["a;b\n"], name), [["a", "b"]])

            self.assertIsNone(csv.register_dialect(name, registered))
            self.assertIs(csv.get_dialect(name), registered)

            self.assertIsNone(
                csv.register_dialect(name, delimiter="|")
            )
            replacement = csv.get_dialect(name)
            self.assertTrue(replacement is not registered)
            self.assertEqual(replacement.delimiter, "|")
            self.assertEqual(registered.delimiter, ";")

            self.assertRaises(
                TypeError,
                csv.register_dialect,
                name,
                replacement,
                badargument=None,
            )
            self.assertIs(csv.get_dialect(name), replacement)
        finally:
            if name in csv.list_dialects():
                self.assertIsNone(csv.unregister_dialect(name))

        self.assertRaises(csv.Error, csv.get_dialect, name)
        self.assertRaises(csv.Error, csv.unregister_dialect, name)

        class BooleanValue:
            def __init__(self, value):
                self.value = value
                self.calls = 0

            def __bool__(self):
                self.calls += 1
                return self.value

        attributes = (
            "delimiter",
            "quotechar",
            "escapechar",
            "doublequote",
            "skipinitialspace",
            "lineterminator",
            "quoting",
            "strict",
        )
        doublequote = BooleanValue(True)
        skipinitialspace = BooleanValue(False)
        strict = BooleanValue(False)
        values = (
            ",",
            '"',
            None,
            doublequote,
            skipinitialspace,
            "\r\n",
            csv.QUOTE_MINIMAL,
            strict,
        )

        class CountingDialect:
            def __init__(self):
                self.accesses = []

            def __getattr__(self, attribute):
                try:
                    index = attributes.index(attribute)
                except ValueError:
                    raise AttributeError(attribute)
                self.accesses.append(attribute)
                return values[index]

        source = CountingDialect()
        dialect = csv.reader([], source).dialect
        self.assertEqual(source.accesses, list(attributes))
        self.assertEqual(doublequote.calls, 1)
        self.assertEqual(skipinitialspace.calls, 1)
        self.assertEqual(strict.calls, 1)
        self.assertIs(dialect.doublequote, True)
        self.assertIs(dialect.skipinitialspace, False)
        self.assertIs(dialect.strict, False)

        source = CountingDialect()
        self.assertRaises(
            TypeError,
            csv.reader,
            [],
            source,
            badargument=None,
        )
        self.assertEqual(source.accesses, [])

        doublequote = BooleanValue(True)
        skipinitialspace = BooleanValue(False)
        strict = BooleanValue(False)
        values = (
            "::",
            '"',
            None,
            doublequote,
            skipinitialspace,
            "\r\n",
            csv.QUOTE_MINIMAL,
            strict,
        )
        source = CountingDialect()
        self.assertRaises(TypeError, csv.reader, [], source)
        self.assertEqual(doublequote.calls, 0)
        self.assertEqual(skipinitialspace.calls, 0)
        self.assertEqual(strict.calls, 0)

    def test_implicit_dialect_defaults_ignore_excel_registry_changes(self):
        original_excel = csv.get_dialect("excel")
        default_name = "implicit-default"
        none_name = "implicit-none"
        explicit_name = "explicit-excel"
        implicit_names = (default_name, none_name)
        temporary_names = implicit_names + (explicit_name,)

        def assert_implicit_defaults():
            parsed = csv.reader(["a,b\r\n"])
            self.assertEqual(parsed.dialect.delimiter, ",")
            self.assertEqual(parsed.dialect.lineterminator, "\r\n")
            self.assertEqual(list(parsed), [["a", "b"]])

            parsed = csv.reader(["a,b\r\n"], None)
            self.assertEqual(parsed.dialect.delimiter, ",")
            self.assertEqual(parsed.dialect.lineterminator, "\r\n")
            self.assertEqual(list(parsed), [["a", "b"]])

            sink = _RecordingSink(self)
            direct_writer = csv.writer(sink)
            self.assertEqual(direct_writer.dialect.delimiter, ",")
            self.assertEqual(
                direct_writer.dialect.lineterminator, "\r\n"
            )
            direct_writer.writerow(["a", "b"])
            self.assertEqual(sink.value(), "a,b\r\n")

            sink = _RecordingSink(self)
            none_writer = csv.writer(sink, None)
            self.assertEqual(none_writer.dialect.delimiter, ",")
            self.assertEqual(
                none_writer.dialect.lineterminator, "\r\n"
            )
            none_writer.writerow(["a", "b"])
            self.assertEqual(sink.value(), "a,b\r\n")

            csv.register_dialect(default_name)
            csv.register_dialect(none_name, None)
            for name in implicit_names:
                dialect = csv.get_dialect(name)
                self.assertEqual(dialect.delimiter, ",")
                self.assertEqual(dialect.lineterminator, "\r\n")

            source = ['1,",3,",5']
            parsed = csv.reader(
                source, quotechar=None, escapechar="\\"
            )
            self.assertEqual(parsed.dialect.quoting, csv.QUOTE_NONE)
            self.assertEqual(list(parsed), [["1", '"', "3", '"', "5"]])

            parsed = csv.reader(
                source, None, quotechar=None, escapechar="\\"
            )
            self.assertEqual(parsed.dialect.quoting, csv.QUOTE_NONE)
            self.assertEqual(list(parsed), [["1", '"', "3", '"', "5"]])

            sink = _RecordingSink(self)
            direct_writer = csv.writer(
                sink, quotechar=None, escapechar="\\"
            )
            self.assertEqual(
                direct_writer.dialect.quoting, csv.QUOTE_NONE
            )
            direct_writer.writerow(["a,b"])
            self.assertEqual(sink.value(), "a\\,b\r\n")

            sink = _RecordingSink(self)
            none_writer = csv.writer(
                sink, None, quotechar=None, escapechar="\\"
            )
            self.assertEqual(none_writer.dialect.quoting, csv.QUOTE_NONE)
            none_writer.writerow(["a,b"])
            self.assertEqual(sink.value(), "a\\,b\r\n")

            csv.register_dialect(
                default_name, quotechar=None, escapechar="\\"
            )
            csv.register_dialect(
                none_name, None, quotechar=None, escapechar="\\"
            )
            for name in implicit_names:
                dialect = csv.get_dialect(name)
                self.assertEqual(dialect.delimiter, ",")
                self.assertIsNone(dialect.quotechar)
                self.assertEqual(dialect.quoting, csv.QUOTE_NONE)

        try:
            csv.register_dialect(
                "excel",
                original_excel,
                delimiter=";",
                lineterminator="\n",
            )

            assert_implicit_defaults()

            self.assertEqual(
                list(csv.reader(["a;b\n"], "excel")), [["a", "b"]]
            )
            sink = _RecordingSink(self)
            csv.writer(sink, "excel").writerow(["a", "b"])
            self.assertEqual(sink.value(), "a;b\n")
            csv.register_dialect(explicit_name, "excel")
            explicit = csv.get_dialect(explicit_name)
            self.assertEqual(explicit.delimiter, ";")
            self.assertEqual(explicit.lineterminator, "\n")

            dictionaries = csv.DictReader(["name;value\n", "Ada;1\n"])
            self.assertEqual(
                next(dictionaries), {"name": "Ada", "value": "1"}
            )
            sink = _RecordingSink(self)
            dictionaries = csv.DictWriter(sink, ("name", "value"))
            dictionaries.writerow({"name": "Ada", "value": 1})
            self.assertEqual(sink.value(), "Ada;1\n")

            csv.unregister_dialect("excel")
            assert_implicit_defaults()

            self.assertRaises(csv.Error, csv.reader, [], "excel")
            self.assertRaises(
                csv.Error, csv.writer, _RecordingSink(self), "excel"
            )
            self.assertRaises(
                csv.Error,
                csv.register_dialect,
                explicit_name,
                "excel",
            )
            self.assertIs(csv.get_dialect(explicit_name), explicit)
            self.assertRaises(csv.Error, csv.DictReader, [])
            self.assertRaises(
                csv.Error,
                csv.DictWriter,
                _RecordingSink(self),
                ("name",),
            )
        finally:
            for name in temporary_names:
                if name in csv.list_dialects():
                    csv.unregister_dialect(name)
            if "excel" in csv.list_dialects():
                csv.unregister_dialect("excel")
            csv.register_dialect("excel", original_excel)

    def test_dialect_snapshots_reject_all_normal_mutation(self):
        name = "immutable-snapshot"
        attributes = (
            "delimiter",
            "quotechar",
            "escapechar",
            "doublequote",
            "skipinitialspace",
            "lineterminator",
            "quoting",
            "strict",
        )

        try:
            csv.register_dialect(name, delimiter=";")
            snapshots = (
                csv.get_dialect(name),
                csv.reader([]).dialect,
                csv.reader([], delimiter="|").dialect,
            )

            for snapshot in snapshots:
                before = tuple(
                    getattr(snapshot, attribute)
                    for attribute in attributes
                )

                for attribute in attributes:
                    self.assertRaises(
                        AttributeError,
                        setattr,
                        snapshot,
                        attribute,
                        None,
                    )
                    self.assertRaises(
                        AttributeError, delattr, snapshot, attribute
                    )

                self.assertRaises(
                    AttributeError,
                    setattr,
                    snapshot,
                    "_values",
                    ("changed",),
                )
                self.assertRaises(
                    AttributeError, delattr, snapshot, "_values"
                )
                self.assertRaises(
                    AttributeError,
                    setattr,
                    snapshot,
                    "arbitrary_attribute",
                    True,
                )
                self.assertRaises(
                    AttributeError,
                    delattr,
                    snapshot,
                    "arbitrary_attribute",
                )

                self.assertEqual(
                    tuple(
                        getattr(snapshot, attribute)
                        for attribute in attributes
                    ),
                    before,
                )
                delimiter = snapshot.delimiter
                self.assertEqual(
                    list(csv.reader(["a" + delimiter + "b\r\n"], snapshot)),
                    [["a", "b"]],
                )
        finally:
            if name in csv.list_dialects():
                csv.unregister_dialect(name)

    def test_argument_defaults_and_non_iterable_rows(self):
        source = ['1,",3,",5']

        parsed = csv.reader(
            source, quotechar=None, escapechar="\\"
        )
        self.assertEqual(parsed.dialect.quoting, csv.QUOTE_NONE)
        self.assertEqual(
            list(parsed), [["1", '"', "3", '"', "5"]]
        )

        parsed = csv.reader(
            source, None, quotechar=None, escapechar="\\"
        )
        self.assertEqual(parsed.dialect.quoting, csv.QUOTE_NONE)
        self.assertEqual(
            list(parsed), [["1", '"', "3", '"', "5"]]
        )

        sink = _RecordingSink(self)
        direct_writer = csv.writer(
            sink, quotechar=None, escapechar="\\"
        )
        self.assertEqual(direct_writer.dialect.quoting, csv.QUOTE_NONE)
        direct_writer.writerow(["a,b"])
        self.assertEqual(sink.value(), "a\\,b\r\n")

        sink = _RecordingSink(self)
        none_writer = csv.writer(
            sink, None, quotechar=None, escapechar="\\"
        )
        self.assertEqual(none_writer.dialect.quoting, csv.QUOTE_NONE)
        none_writer.writerow(["a,b"])
        self.assertEqual(sink.value(), "a\\,b\r\n")

        explicit_none = csv.reader(
            [], quotechar=None, quoting=csv.QUOTE_NONE
        )
        self.assertEqual(explicit_none.dialect.quoting, csv.QUOTE_NONE)
        for quoting in (
            csv.QUOTE_MINIMAL,
            csv.QUOTE_ALL,
            csv.QUOTE_NONNUMERIC,
            csv.QUOTE_STRINGS,
            csv.QUOTE_NOTNULL,
        ):
            with self.subTest(quoting=quoting):
                self.assertRaises(
                    TypeError,
                    csv.reader,
                    [],
                    quotechar=None,
                    quoting=quoting,
                )

        self.assertRaises(
            TypeError, csv.reader, [], "excel", quotechar=None
        )
        self.assertRaises(
            TypeError,
            csv.writer,
            _RecordingSink(self),
            "excel",
            quotechar=None,
        )
        self.assertRaises(
            TypeError, csv.DictReader, [], quotechar=None
        )
        self.assertRaises(
            TypeError,
            csv.DictWriter,
            _RecordingSink(self),
            ("field",),
            quotechar=None,
        )

        class ImplicitQuoting:
            delimiter = ";"
            quotechar = None
            escapechar = "\\"
            doublequote = True
            skipinitialspace = False
            lineterminator = "\n"
            strict = False

        class ExplicitQuoting(ImplicitQuoting):
            quoting = csv.QUOTE_MINIMAL

        custom = csv.reader([], ImplicitQuoting).dialect
        self.assertEqual(custom.delimiter, ";")
        self.assertEqual(custom.quoting, csv.QUOTE_NONE)
        self.assertRaises(TypeError, csv.reader, [], ExplicitQuoting)

        default_name = "argument-default"
        none_name = "argument-none"
        custom_name = "argument-custom"
        invalid_name = "argument-invalid"
        names = (default_name, none_name, custom_name, invalid_name)
        try:
            csv.register_dialect(
                default_name, quotechar=None, escapechar="\\"
            )
            csv.register_dialect(
                none_name, None, quotechar=None, escapechar="\\"
            )
            csv.register_dialect(custom_name, ImplicitQuoting)

            self.assertEqual(
                csv.get_dialect(default_name).quoting, csv.QUOTE_NONE
            )
            self.assertEqual(
                csv.get_dialect(none_name).quoting, csv.QUOTE_NONE
            )
            self.assertEqual(
                csv.get_dialect(custom_name).quoting, csv.QUOTE_NONE
            )
            self.assertEqual(
                list(csv.reader(["a\\,b\n"], default_name)),
                [["a,b"]],
            )
            self.assertRaises(
                TypeError,
                csv.register_dialect,
                invalid_name,
                "excel",
                quotechar=None,
            )
        finally:
            for name in names:
                if name in csv.list_dialects():
                    csv.unregister_dialect(name)

        class IteratorTypeError:
            def __iter__(self):
                raise TypeError("not iterable")

        class IteratorValueError:
            def __iter__(self):
                raise ValueError("bad row")

        class IteratorOSError:
            def __iter__(self):
                raise OSError("bad row")

        class LaterTypeError:
            def __init__(self):
                self._index = 0

            def __iter__(self):
                return self

            def __next__(self):
                if self._index == 0:
                    self._index = 1
                    return "field"
                raise TypeError("failed while consuming fields")

        sink = _RecordingSink(self)
        row_writer = csv.writer(sink)
        for row in (None, 1, IteratorTypeError()):
            self.assertRaises(csv.Error, row_writer.writerow, row)
            self.assertEqual(sink.value(), "")

        self.assertRaises(
            ValueError, row_writer.writerow, IteratorValueError()
        )
        self.assertEqual(sink.value(), "")
        self.assertRaises(
            OSError, row_writer.writerow, IteratorOSError()
        )
        self.assertEqual(sink.value(), "")
        self.assertRaises(TypeError, row_writer.writerow, LaterTypeError())
        self.assertEqual(sink.value(), "")
        self.assertRaises(TypeError, row_writer.writerows, None)
        self.assertEqual(sink.value(), "")

        self.assertEqual(row_writer.writerow(["ok"]), 4)
        self.assertEqual(sink.value(), "ok\r\n")

    def test_quote_strings_and_quote_notnull_value_classification(self):
        class DelimitedValue:
            def __str__(self):
                return "a,b"

        class EmptyValue:
            def __str__(self):
                return ""

        values = [None, "", 1, 2.5, True, "text"]

        sink = _RecordingSink(self)
        csv.writer(sink, quoting=csv.QUOTE_STRINGS).writerow(values)
        self.assertEqual(
            sink.value(), ',"",1,2.5,True,"text"\r\n'
        )

        sink = _RecordingSink(self)
        csv.writer(sink, quoting=csv.QUOTE_NOTNULL).writerow(values)
        self.assertEqual(
            sink.value(), ',"","1","2.5","True","text"\r\n'
        )

        strings = _read(
            [',"","1",2.5\r\n'], quoting=csv.QUOTE_STRINGS
        )
        self.assertEqual(strings, [[None, "", "1", 2.5]])
        self.assertTrue(isinstance(strings[0][3], float))
        self.assertRaises(
            ValueError,
            lambda: _read(["True\r\n"], quoting=csv.QUOTE_STRINGS),
        )

        self.assertEqual(
            _read(
                [',"",1,2.5,True\r\n'],
                quoting=csv.QUOTE_NOTNULL,
            ),
            [[None, "", "1", "2.5", "True"]],
        )

        for quoting in (csv.QUOTE_STRINGS, csv.QUOTE_NOTNULL):
            sink = _RecordingSink(self)
            csv.writer(sink, quoting=quoting).writerow(
                [DelimitedValue()]
            )
            self.assertEqual(sink.value(), '"a,b"\r\n')

            sink = _RecordingSink(self)
            csv.writer(sink, quoting=quoting).writerow([EmptyValue()])
            self.assertEqual(sink.value(), '""\r\n')

    def test_sniffer_bounded_analysis_and_errors(self):
        sniffer = csv.Sniffer()

        dialect = sniffer.sniff("name;value\nAda;1\n")
        self.assertEqual(dialect.delimiter, ";")
        self.assertEqual(
            list(csv.reader(["name;value\n", "Ada;1\n"], dialect)),
            [["name", "value"], ["Ada", "1"]],
        )

        self.assertEqual(
            sniffer.sniff("a,b;c\nd,e;f\n", delimiters=";").delimiter,
            ";",
        )
        self.assertEqual(
            sniffer.sniff(
                '"a","b";x\n"c","d";y\n', delimiters=";"
            ).delimiter,
            ";",
        )
        self.assertRaises(
            csv.Error,
            lambda: sniffer.sniff("a,b\nc,d\n", delimiters=";"),
        )
        self.assertEqual(
            sniffer.sniff("a\0b\nc\0d\n").delimiter,
            "\0",
        )

        self.assertEqual(
            sniffer.sniff("a,b;c\nx,y,z;w\n", delimiters=",;").delimiter,
            ";",
        )

        crlf_sample = "name;value\r\nAda;1\r\nBob;2\r\n"
        self.assertEqual(sniffer.sniff(crlf_sample).delimiter, ";")
        self.assertIs(sniffer.has_header(crlf_sample), True)

        import csv._sniffer as sniffer_module

        physical_lines = "a,b\r\nc,d\re,f\nlast"
        lines = sniffer_module._sniffer_lines(
            physical_lines, len(physical_lines)
        )
        self.assertIs(iter(lines), lines)
        self.assertEqual(next(lines), "a,b\r\n")
        self.assertEqual(next(lines), "c,d\r")
        self.assertEqual(next(lines), "e,f\n")
        self.assertEqual(next(lines), "last")
        self.assertRaises(StopIteration, lambda: next(lines))

        complex_sample = (
            "name,city\n"
            "1+2j,3+4j\n"
            "5+6j,7+8j\n"
        )
        self.assertIs(sniffer.has_header(complex_sample), True)
        self.assertIs(
            sniffer.has_header(
                "1+2j,3+4j\n5+6j,7+8j\n"
            ),
            False,
        )

        plus_lines = ["'a'+ 'b'+ 'c'\n", "'d'+ 'e'+ 'f'\n"]
        dialect = sniffer.sniff("".join(plus_lines), delimiters="+")
        self.assertEqual(dialect.delimiter, "+")
        self.assertEqual(dialect.quotechar, "'")
        self.assertIs(dialect.skipinitialspace, True)
        self.assertEqual(
            list(csv.reader(plus_lines, dialect)),
            [["a", "b", "c"], ["d", "e", "f"]],
        )

        section_lines = ["'a'§b§'c'\n", "'d'§e§'f'\n"]
        dialect = sniffer.sniff(
            "".join(section_lines), delimiters="§"
        )
        self.assertEqual(dialect.delimiter, "§")
        self.assertEqual(dialect.quotechar, "'")
        self.assertEqual(
            list(csv.reader(section_lines, dialect)),
            [["a", "b", "c"], ["d", "e", "f"]],
        )

        character_prefix = (
            ("a" * 31 + "," + "b" * 31 + "\n") * 16
        )
        self.assertEqual(len(character_prefix), 1024)
        self.assertEqual(
            sniffer.sniff(character_prefix + "x:y\n" * 64).delimiter,
            ",",
        )

        line_prefix = "a,b\n" * 64
        self.assertEqual(
            sniffer.sniff(line_prefix + "x:y\n" * 64).delimiter,
            ",",
        )

        self.assertRaises(TypeError, sniffer.sniff, 1)
        self.assertRaises(
            TypeError, sniffer.sniff, "a,b\nc,d\n", 1
        )
        self.assertRaises(csv.Error, sniffer.sniff, "\n\n\n")
        self.assertRaises(csv.Error, sniffer.sniff, "abc\ndef\nghi")

    def test_reader_is_lazy_and_reports_physical_line_number(self):
        source = _LineSource(
            ["a,b\r\n", '"long\r\n', 'field",c\r\n', "d,e"]
        )
        parsed = csv.reader(source)
        self.assertEqual(parsed.line_num, 0)

        self.assertEqual(next(parsed), ["a", "b"])
        self.assertEqual(source.consumed, 1)
        self.assertEqual(parsed.line_num, 1)

        self.assertEqual(next(parsed), ["long\r\nfield", "c"])
        self.assertEqual(source.consumed, 3)
        self.assertEqual(parsed.line_num, 3)

        self.assertEqual(next(parsed), ["d", "e"])
        self.assertEqual(source.consumed, 4)
        self.assertEqual(parsed.line_num, 4)
        self.assertRaises(StopIteration, lambda: next(parsed))

    def test_reader_reentrancy_preserves_state_and_source_position(self):
        class PropagatingSource:
            def __init__(self):
                self.reader = None
                self.calls = 0
                self._triggered = False
                self._index = 0
                self._lines = ("a,b\r\n", "c,d\r\n")

            def __iter__(self):
                return self

            def __next__(self):
                self.calls += 1
                if not self._triggered:
                    self._triggered = True
                    next(self.reader)
                if self._index >= len(self._lines):
                    raise StopIteration
                line = self._lines[self._index]
                self._index += 1
                return line

        source = PropagatingSource()
        parsed = csv.reader(source)
        source.reader = parsed

        self.assertRaises(csv.Error, lambda: next(parsed))
        self.assertEqual(source.calls, 1)
        self.assertEqual(parsed.line_num, 0)
        self.assertEqual(next(parsed), ["a", "b"])
        self.assertEqual(parsed.line_num, 1)
        self.assertEqual(next(parsed), ["c", "d"])
        self.assertEqual(parsed.line_num, 2)

        class CatchingMultilineSource:
            def __init__(self):
                self.reader = None
                self.calls = 0
                self.reentry_errors = 0
                self._index = 0
                self._lines = (
                    '"left\r\n',
                    'right",tail\r\n',
                    "next,row\r\n",
                )

            def __iter__(self):
                return self

            def __next__(self):
                self.calls += 1
                if self._index == 1:
                    try:
                        next(self.reader)
                    except csv.Error:
                        self.reentry_errors += 1
                if self._index >= len(self._lines):
                    raise StopIteration
                line = self._lines[self._index]
                self._index += 1
                return line

        source = CatchingMultilineSource()
        parsed = csv.reader(source)
        source.reader = parsed

        self.assertEqual(next(parsed), ["left\r\nright", "tail"])
        self.assertEqual(source.reentry_errors, 1)
        self.assertEqual(source.calls, 2)
        self.assertEqual(parsed.line_num, 2)
        self.assertEqual(next(parsed), ["next", "row"])
        self.assertEqual(source.calls, 3)
        self.assertEqual(parsed.line_num, 3)

    def test_reader_rejects_non_text_input(self):
        self.assertRaises(
            csv.Error, lambda: list(csv.reader([b"a,b\r\n"]))
        )
        self.assertRaises(
            csv.Error, lambda: list(csv.reader(["a,b\r\n", 3]))
        )
        self.assertRaises(
            csv.Error, lambda: list(csv.reader(["a,b\nc,d\n"]))
        )
        self.assertRaises(TypeError, lambda: csv.reader(123))

        source = _LineSource(["a,b\r\n", 3, "c,d\r\n"])
        parsed = csv.reader(source)
        self.assertEqual(next(parsed), ["a", "b"])
        self.assertEqual(parsed.line_num, 1)
        self.assertRaises(csv.Error, lambda: next(parsed))
        self.assertEqual(source.consumed, 2)
        self.assertEqual(parsed.line_num, 1)
        self.assertEqual(next(parsed), ["c", "d"])
        self.assertEqual(source.consumed, 3)
        self.assertEqual(parsed.line_num, 2)

        class ResumableSource:
            def __init__(self):
                self.index = 0

            def __iter__(self):
                return self

            def __next__(self):
                index = self.index
                self.index += 1
                if index == 0:
                    return "first,row\r\n"
                if index == 1:
                    raise StopIteration
                if index == 2:
                    return "second,row\r\n"
                raise StopIteration

        parsed = csv.reader(ResumableSource())
        self.assertEqual(next(parsed), ["first", "row"])
        self.assertEqual(parsed.line_num, 1)
        self.assertRaises(StopIteration, lambda: next(parsed))
        self.assertEqual(parsed.line_num, 1)
        self.assertEqual(next(parsed), ["second", "row"])
        self.assertEqual(parsed.line_num, 2)
        self.assertRaises(StopIteration, lambda: next(parsed))

    def test_field_size_limit_default_boundaries_and_validation(self):
        original = csv.field_size_limit()
        self.assertEqual(original, 1024)
        try:
            boundary = "x" * original
            self.assertEqual(_read([boundary]), [[boundary]])
            self.assertRaises(csv.Error, lambda: _read([boundary + "x"]))

            previous = csv.field_size_limit(8)
            self.assertEqual(previous, original)
            self.assertEqual(csv.field_size_limit(), 8)
            self.assertEqual(_read(["12345678\r\n"]), [["12345678"]])
            self.assertRaises(
                csv.Error, lambda: _read(["123456789\r\n"])
            )
            self.assertRaises(
                csv.Error,
                lambda: _read(["123456789\r\n"], strict=True),
            )
            previous = csv.field_size_limit(new_limit=7)
            self.assertEqual(previous, 8)
            self.assertEqual(csv.field_size_limit(), 7)
            self.assertEqual(_read(["1234567\r\n"]), [["1234567"]])
            self.assertRaises(
                csv.Error, lambda: _read(["12345678\r\n"])
            )
            self.assertRaises(ValueError, lambda: csv.field_size_limit(-1))
            self.assertRaises(TypeError, lambda: csv.field_size_limit(1.5))
        finally:
            csv.field_size_limit(original)

    def test_writer_streams_large_rows_in_small_chunks(self):
        field = "x" * 193
        sink = _RecordingSink(self)
        result = csv.writer(sink).writerow([field])
        expected = field + "\r\n"

        self.assertEqual(sink.value(), expected)
        self.assertEqual(result, len(expected))
        self.assertTrue(len(sink.calls) > 1)
        for call in sink.calls:
            self.assertTrue(len(call) <= 64)
            self.assertTrue(len(call) < len(expected))

        sink = _RecordingSink(self)
        result = csv.writer(sink).writerow(_Fields(self, sink))
        expected = ("x" * 65) + ",end\r\n"
        self.assertEqual(sink.value(), expected)
        self.assertEqual(result, len(expected))
        for call in sink.calls:
            self.assertTrue(len(call) <= 64)

        terminator = "X" * 70
        sink = _RecordingSink(self)
        result = csv.writer(sink, lineterminator=terminator).writerow(
            ["aXb"]
        )
        expected = '"aXb"' + terminator
        self.assertEqual(sink.value(), expected)
        self.assertEqual(result, len(expected))
        self.assertTrue(len(sink.calls) > 1)
        for call in sink.calls:
            self.assertTrue(len(call) <= 64)

    def test_writerows_accepts_one_pass_iterators(self):
        sink = _RecordingSink(self)
        rows = _Rows(self, sink)
        result = csv.writer(sink).writerows(rows)
        self.assertIsNone(result)
        self.assertEqual(rows.consumed, 2)
        self.assertEqual(sink.value(), "a,1\r\nb,2\r\n")

    def test_writer_return_values_and_write_errors(self):
        arbitrary_result = object()
        for expected in (
            None,
            True,
            False,
            17,
            "sink result",
            arbitrary_result,
        ):
            sink = _ResultSink(expected)
            result = csv.writer(sink).writerow(["a", "b"])
            self.assertIs(result, expected)
            self.assertEqual(sink.calls, ["a,b\r\n"])

        empty_result = object()
        sink = _ResultSink(empty_result)
        result = csv.writer(sink, lineterminator="").writerow([])
        self.assertIs(result, empty_result)
        self.assertEqual(sink.calls, [""])

        sink = _RecordingSink(self)
        exact_chunk = ("x" * 62) + "\r\n"
        result = csv.writer(sink).writerow(["x" * 62])
        self.assertEqual(result, 64)
        self.assertEqual(sink.calls, [exact_chunk])

        sink = _RecordingSink(self)
        field = "x" * 130
        result = csv.writer(sink).writerow([field])
        self.assertEqual(result, len(field) + 2)
        self.assertEqual(sink.value(), field + "\r\n")
        self.assertTrue(len(sink.calls) > 2)

        sink = _MixedReturnSink(self)
        result = csv.writer(sink).writerow([field])
        self.assertIsNone(result)
        self.assertEqual(sink.value(), field + "\r\n")
        self.assertTrue(len(sink.calls) > 2)

        outer_result = object()
        inner_result = object()
        sink = _ReentrantSink(outer_result, inner_result)
        writer = csv.writer(sink)
        sink.writer = writer
        result = writer.writerow(["outer"])
        self.assertIs(result, outer_result)
        self.assertIs(sink.inner_write_result, inner_result)
        self.assertEqual(sink.calls, ["outer\r\n", "inner\r\n"])

        inner_result = object()
        sink = _ReentrantSink(
            None,
            inner_result,
            outer_lengths=True,
            reenter_on=1,
        )
        writer = csv.writer(sink)
        sink.writer = writer
        result = writer.writerow([field])
        self.assertEqual(result, len(field) + 2)
        self.assertIs(sink.inner_write_result, inner_result)
        self.assertEqual(sink.calls[0], "x" * 64)
        self.assertEqual(sink.calls[1], "x" * 64)
        self.assertEqual(sink.calls[2], "inner\r\n")
        self.assertEqual(
            "".join((sink.calls[0], sink.calls[1]) + tuple(sink.calls[3:])),
            field + "\r\n",
        )
        for call in sink.calls:
            self.assertTrue(len(call) <= 64)

        self.assertRaises(
            _WriteFailure,
            lambda: csv.writer(_FailingSink()).writerow(["a", "b"]),
        )

        recovered_result = object()
        sink = _FailThenReturnSink(recovered_result)
        writer = csv.writer(sink)
        self.assertRaises(_WriteFailure, lambda: writer.writerow([field]))
        result = writer.writerow(["recovered"])
        self.assertIs(result, recovered_result)
        self.assertEqual(sink.calls[2], "recovered\r\n")

    def test_dict_reader_infers_header_lazily_and_tracks_line_num(self):
        source = _LineSource(
            [
                "name,note\r\n",
                'Ada,"first\r\n',
                'second"\r\n',
                "\r\n",
                "Bob,plain\r\n",
            ]
        )
        rows = csv.DictReader(source)

        self.assertEqual(source.consumed, 0)
        self.assertEqual(rows.line_num, 0)
        self.assertEqual(rows.fieldnames, ["name", "note"])
        self.assertEqual(source.consumed, 1)
        self.assertEqual(rows.line_num, 1)

        self.assertEqual(
            next(rows), {"name": "Ada", "note": "first\r\nsecond"}
        )
        self.assertEqual(source.consumed, 3)
        self.assertEqual(rows.line_num, 3)

        # DictReader skips blank records but counts their physical lines.
        self.assertEqual(next(rows), {"name": "Bob", "note": "plain"})
        self.assertEqual(source.consumed, 5)
        self.assertEqual(rows.line_num, 5)
        self.assertRaises(StopIteration, lambda: next(rows))

    def test_dict_writer_writerows_is_lazy(self):
        sink = _RecordingSink(self)
        dictionaries = _DictRows(self, sink)
        rows = csv.DictWriter(sink, ("name", "value"))

        self.assertIsNone(rows.writerows(dictionaries))
        self.assertEqual(dictionaries.consumed, 2)
        self.assertEqual(sink.value(), "Ada,1\r\nBob,2\r\n")

        sink = _RecordingSink(self)
        rows = csv.DictWriter(sink, ("data",))
        field = "x" * 193
        result = rows.writerow({"data": field})
        self.assertEqual(sink.value(), field + "\r\n")
        self.assertEqual(result, len(sink.value()))
        for call in sink.calls:
            self.assertTrue(len(call) <= 64)

    def test_dict_writer_propagates_write_results_and_errors(self):
        sink = _NoneSink()
        rows = csv.DictWriter(sink, ("name", "value"))
        self.assertIsNone(rows.writeheader())
        self.assertIsNone(rows.writerow({"name": "Ada", "value": 1}))
        self.assertEqual(
            "".join(sink.calls), "name,value\r\nAda,1\r\n"
        )

        self.assertRaises(
            _WriteFailure,
            lambda: csv.DictWriter(
                _FailingSink(), ("name",)
            ).writerow({"name": "Ada"}),
        )


if __name__ == "__main__":
    result = unittest.main()
    if not result.wasSuccessful():
        raise SystemExit(1)
