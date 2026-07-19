# Copyright (C) 2001 Python Software Foundation
#
# MicroPython adaptation of CPython's Lib/test/test_csv.py.  The source used
# for this port is retained at test_from_cpython/test_csv.py.  Test methods
# remain in source order and preserve their original class and method names.

import sys

if "." not in sys.path:
    sys.path.insert(0, ".")

import csv
import unittest


class _MemoryText:
    """Small seekable text stream replacing StringIO and TemporaryFile."""

    def __init__(self, initial_value=""):
        self._value = initial_value
        self._position = 0

    def write(self, text):
        if not isinstance(text, str):
            raise TypeError("text stream requires str")
        end = self._position + len(text)
        self._value = (
            self._value[: self._position] + text + self._value[end:]
        )
        self._position = end
        return len(text)

    def read(self):
        value = self._value[self._position :]
        self._position = len(self._value)
        return value

    def readline(self):
        if self._position >= len(self._value):
            return ""

        start = self._position
        index = start
        while index < len(self._value):
            character = self._value[index]
            if character == "\r":
                index += 1
                if index < len(self._value) and self._value[index] == "\n":
                    index += 1
                break
            if character == "\n":
                index += 1
                break
            index += 1

        self._position = index
        return self._value[start:index]

    def seek(self, position):
        if position < 0:
            raise ValueError("negative seek position")
        self._position = position
        return position

    def getvalue(self):
        return self._value

    def __iter__(self):
        return self

    def __next__(self):
        line = self.readline()
        if line == "":
            raise StopIteration
        return line

    def __enter__(self):
        return self

    def __exit__(self, exception_type, exception, traceback):
        return False


StringIO = _MemoryText


def TemporaryFile(*args, **kwargs):
    return _MemoryText()


def _permutations(values):
    """Yield permutations with Heap's algorithm and constant extra storage."""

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
                values[index],
                values[swap_index],
            )
            yield tuple(values)
            counters[index] += 1
            index = 0
        else:
            counters[index] = 0
            index += 1


# Test_Csv


class Test_Csv(unittest.TestCase):
    """Portable tests for the underlying CSV reader and writer."""

    def _write_test(self, fields, expected, **kwargs):
        with TemporaryFile() as fileobj:
            writer = csv.writer(fileobj, **kwargs)
            writer.writerow(fields)
            fileobj.seek(0)
            self.assertEqual(
                fileobj.read(), expected + writer.dialect.lineterminator
            )

    def _write_error_test(self, exception_type, fields, **kwargs):
        with TemporaryFile() as fileobj:
            writer = csv.writer(fileobj, **kwargs)
            self.assertRaises(exception_type, writer.writerow, fields)
            fileobj.seek(0)
            self.assertEqual(fileobj.read(), "")

    def _read_test(self, input_rows, expected, **kwargs):
        self.assertEqual(list(csv.reader(input_rows, **kwargs)), expected)

    def test_reader_arg_valid(self):
        def test_arg_valid(ctor, arg):
            ctor(arg)
            self.assertRaises(TypeError, ctor)
            self.assertRaises(TypeError, ctor, None)
            self.assertRaises(TypeError, ctor, arg, bad_attr=0)
            self.assertRaises(TypeError, ctor, arg, delimiter="")
            self.assertRaises(TypeError, ctor, arg, escapechar="")
            self.assertRaises(TypeError, ctor, arg, quotechar="")
            self.assertRaises(TypeError, ctor, arg, delimiter="^^")
            self.assertRaises(TypeError, ctor, arg, escapechar="^^")
            self.assertRaises(TypeError, ctor, arg, quotechar="^^")
            self.assertRaises(csv.Error, ctor, arg, "foo")
            self.assertRaises(TypeError, ctor, arg, delimiter=None)
            self.assertRaises(TypeError, ctor, arg, delimiter=1)
            self.assertRaises(TypeError, ctor, arg, escapechar=1)
            self.assertRaises(TypeError, ctor, arg, quotechar=1)
            self.assertRaises(TypeError, ctor, arg, lineterminator=None)
            self.assertRaises(TypeError, ctor, arg, lineterminator=1)
            self.assertRaises(TypeError, ctor, arg, quoting=None)
            self.assertRaises(
                TypeError,
                ctor,
                arg,
                quoting=csv.QUOTE_ALL,
                quotechar="",
            )
            self.assertRaises(
                TypeError,
                ctor,
                arg,
                quoting=csv.QUOTE_ALL,
                quotechar=None,
            )
            self.assertRaises(
                TypeError,
                ctor,
                arg,
                quoting=csv.QUOTE_NONE,
                quotechar="",
            )
            self.assertRaises(ValueError, ctor, arg, delimiter="\n")
            self.assertRaises(ValueError, ctor, arg, escapechar="\n")
            self.assertRaises(ValueError, ctor, arg, quotechar="\n")
            self.assertRaises(ValueError, ctor, arg, delimiter="\r")
            self.assertRaises(ValueError, ctor, arg, escapechar="\r")
            self.assertRaises(ValueError, ctor, arg, quotechar="\r")
            ctor(arg, delimiter=" ")
            ctor(arg, escapechar=" ")
            ctor(arg, quotechar=" ")
            ctor(arg, delimiter="\t", skipinitialspace=True)
            ctor(arg, escapechar="\t", skipinitialspace=True)
            ctor(arg, quotechar="\t", skipinitialspace=True)
            ctor(arg, delimiter=" ", skipinitialspace=True)
            self.assertRaises(
                ValueError,
                ctor,
                arg,
                escapechar=" ",
                skipinitialspace=True,
            )
            self.assertRaises(
                ValueError,
                ctor,
                arg,
                quotechar=" ",
                skipinitialspace=True,
            )
            ctor(arg, delimiter="^")
            ctor(arg, escapechar="^")
            ctor(arg, quotechar="^")
            self.assertRaises(ValueError, ctor, arg, delimiter="^", escapechar="^")
            self.assertRaises(ValueError, ctor, arg, delimiter="^", quotechar="^")
            self.assertRaises(ValueError, ctor, arg, escapechar="^", quotechar="^")
            ctor(arg, delimiter="\x85")
            ctor(arg, escapechar="\x85")
            ctor(arg, quotechar="\x85")
            ctor(arg, lineterminator="\x85")
            self.assertRaises(
                ValueError,
                ctor,
                arg,
                delimiter="\x85",
                lineterminator="\x85",
            )
            self.assertRaises(
                ValueError,
                ctor,
                arg,
                escapechar="\x85",
                lineterminator="\x85",
            )
            self.assertRaises(
                ValueError,
                ctor,
                arg,
                quotechar="\x85",
                lineterminator="\x85",
            )

        class BadIterable:
            def __iter__(self):
                raise OSError

        test_arg_valid(csv.reader, [])
        self.assertRaises(OSError, csv.reader, BadIterable())


    def test_writer_arg_valid(self):
        def test_arg_valid(ctor, arg):
            ctor(arg)
            self.assertRaises(TypeError, ctor)
            self.assertRaises(TypeError, ctor, None)
            self.assertRaises(TypeError, ctor, arg, bad_attr=0)
            self.assertRaises(TypeError, ctor, arg, delimiter="")
            self.assertRaises(TypeError, ctor, arg, escapechar="")
            self.assertRaises(TypeError, ctor, arg, quotechar="")
            self.assertRaises(TypeError, ctor, arg, delimiter="^^")
            self.assertRaises(TypeError, ctor, arg, escapechar="^^")
            self.assertRaises(TypeError, ctor, arg, quotechar="^^")
            self.assertRaises(csv.Error, ctor, arg, "foo")
            self.assertRaises(TypeError, ctor, arg, delimiter=None)
            self.assertRaises(TypeError, ctor, arg, delimiter=1)
            self.assertRaises(TypeError, ctor, arg, escapechar=1)
            self.assertRaises(TypeError, ctor, arg, quotechar=1)
            self.assertRaises(TypeError, ctor, arg, lineterminator=None)
            self.assertRaises(TypeError, ctor, arg, lineterminator=1)
            self.assertRaises(TypeError, ctor, arg, quoting=None)
            self.assertRaises(
                TypeError,
                ctor,
                arg,
                quoting=csv.QUOTE_ALL,
                quotechar="",
            )
            self.assertRaises(
                TypeError,
                ctor,
                arg,
                quoting=csv.QUOTE_ALL,
                quotechar=None,
            )
            self.assertRaises(
                TypeError,
                ctor,
                arg,
                quoting=csv.QUOTE_NONE,
                quotechar="",
            )
            self.assertRaises(ValueError, ctor, arg, delimiter="\n")
            self.assertRaises(ValueError, ctor, arg, escapechar="\n")
            self.assertRaises(ValueError, ctor, arg, quotechar="\n")
            self.assertRaises(ValueError, ctor, arg, delimiter="\r")
            self.assertRaises(ValueError, ctor, arg, escapechar="\r")
            self.assertRaises(ValueError, ctor, arg, quotechar="\r")
            ctor(arg, delimiter=" ")
            ctor(arg, escapechar=" ")
            ctor(arg, quotechar=" ")
            ctor(arg, delimiter="\t", skipinitialspace=True)
            ctor(arg, escapechar="\t", skipinitialspace=True)
            ctor(arg, quotechar="\t", skipinitialspace=True)
            ctor(arg, delimiter=" ", skipinitialspace=True)
            self.assertRaises(
                ValueError,
                ctor,
                arg,
                escapechar=" ",
                skipinitialspace=True,
            )
            self.assertRaises(
                ValueError,
                ctor,
                arg,
                quotechar=" ",
                skipinitialspace=True,
            )
            ctor(arg, delimiter="^")
            ctor(arg, escapechar="^")
            ctor(arg, quotechar="^")
            self.assertRaises(ValueError, ctor, arg, delimiter="^", escapechar="^")
            self.assertRaises(ValueError, ctor, arg, delimiter="^", quotechar="^")
            self.assertRaises(ValueError, ctor, arg, escapechar="^", quotechar="^")
            ctor(arg, delimiter="\x85")
            ctor(arg, escapechar="\x85")
            ctor(arg, quotechar="\x85")
            ctor(arg, lineterminator="\x85")
            self.assertRaises(
                ValueError,
                ctor,
                arg,
                delimiter="\x85",
                lineterminator="\x85",
            )
            self.assertRaises(
                ValueError,
                ctor,
                arg,
                escapechar="\x85",
                lineterminator="\x85",
            )
            self.assertRaises(
                ValueError,
                ctor,
                arg,
                quotechar="\x85",
                lineterminator="\x85",
            )

        class BadWriter:
            @property
            def write(self):
                raise OSError

        test_arg_valid(csv.writer, StringIO())
        self.assertRaises(OSError, csv.writer, BadWriter())


    def test_reader_attrs(self):
        obj = csv.reader([])
        self.assertTrue(obj.dialect.delimiter == ",")
        self.assertTrue(obj.dialect.doublequote is True)
        self.assertTrue(obj.dialect.escapechar is None)
        self.assertTrue(obj.dialect.lineterminator == "\r\n")
        self.assertTrue(obj.dialect.quotechar == '"')
        self.assertTrue(obj.dialect.quoting == csv.QUOTE_MINIMAL)
        self.assertTrue(obj.dialect.skipinitialspace is False)
        self.assertTrue(obj.dialect.strict is False)


    def test_writer_attrs(self):
        obj = csv.writer(StringIO())
        self.assertTrue(obj.dialect.delimiter == ",")
        self.assertTrue(obj.dialect.doublequote is True)
        self.assertTrue(obj.dialect.escapechar is None)
        self.assertTrue(obj.dialect.lineterminator == "\r\n")
        self.assertTrue(obj.dialect.quotechar == '"')
        self.assertTrue(obj.dialect.quoting == csv.QUOTE_MINIMAL)
        self.assertTrue(obj.dialect.skipinitialspace is False)
        self.assertTrue(obj.dialect.strict is False)


    def test_reader_kw_attrs(self):
        kwargs = dict(
            delimiter=":",
            doublequote=False,
            escapechar="\\",
            lineterminator="\r",
            quotechar="*",
            quoting=csv.QUOTE_NONE,
            skipinitialspace=True,
            strict=True,
        )
        obj = csv.reader([], **kwargs)
        self.assertTrue(obj.dialect.delimiter == ":")
        self.assertTrue(obj.dialect.doublequote is False)
        self.assertTrue(obj.dialect.escapechar == "\\")
        self.assertTrue(obj.dialect.lineterminator == "\r")
        self.assertTrue(obj.dialect.quotechar == "*")
        self.assertTrue(obj.dialect.quoting == csv.QUOTE_NONE)
        self.assertTrue(obj.dialect.skipinitialspace is True)
        self.assertTrue(obj.dialect.strict is True)


    def test_writer_kw_attrs(self):
        kwargs = dict(
            delimiter=":",
            doublequote=False,
            escapechar="\\",
            lineterminator="\r",
            quotechar="*",
            quoting=csv.QUOTE_NONE,
            skipinitialspace=True,
            strict=True,
        )
        obj = csv.writer(StringIO(), **kwargs)
        self.assertTrue(obj.dialect.delimiter == ":")
        self.assertTrue(obj.dialect.doublequote is False)
        self.assertTrue(obj.dialect.escapechar == "\\")
        self.assertTrue(obj.dialect.lineterminator == "\r")
        self.assertTrue(obj.dialect.quotechar == "*")
        self.assertTrue(obj.dialect.quoting == csv.QUOTE_NONE)
        self.assertTrue(obj.dialect.skipinitialspace is True)
        self.assertTrue(obj.dialect.strict is True)


    def test_reader_dialect_attrs(self):
        class dialect:
            delimiter = "-"
            doublequote = False
            escapechar = "^"
            lineterminator = "$"
            quotechar = "#"
            quoting = csv.QUOTE_ALL
            skipinitialspace = True
            strict = False

        obj = csv.reader([], dialect)
        self.assertTrue(obj.dialect.delimiter == "-")
        self.assertTrue(obj.dialect.doublequote is False)
        self.assertTrue(obj.dialect.escapechar == "^")
        self.assertTrue(obj.dialect.lineterminator == "$")
        self.assertTrue(obj.dialect.quotechar == "#")
        self.assertTrue(obj.dialect.quoting == csv.QUOTE_ALL)
        self.assertTrue(obj.dialect.skipinitialspace is True)
        self.assertTrue(obj.dialect.strict is False)


    def test_writer_dialect_attrs(self):
        class dialect:
            delimiter = "-"
            doublequote = False
            escapechar = "^"
            lineterminator = "$"
            quotechar = "#"
            quoting = csv.QUOTE_ALL
            skipinitialspace = True
            strict = False

        obj = csv.writer(StringIO(), dialect)
        self.assertTrue(obj.dialect.delimiter == "-")
        self.assertTrue(obj.dialect.doublequote is False)
        self.assertTrue(obj.dialect.escapechar == "^")
        self.assertTrue(obj.dialect.lineterminator == "$")
        self.assertTrue(obj.dialect.quotechar == "#")
        self.assertTrue(obj.dialect.quoting == csv.QUOTE_ALL)
        self.assertTrue(obj.dialect.skipinitialspace is True)
        self.assertTrue(obj.dialect.strict is False)


    def test_write_arg_valid(self):
        class BadIterable:
            def __iter__(self):
                raise OSError

        class BadList:
            def __len__(self):
                return 10

            def __getitem__(self, index):
                if index > 2:
                    raise OSError

        class BadItem:
            def __str__(self):
                raise OSError

        self._write_error_test((csv.Error, TypeError), None)
        self._write_error_test(OSError, BadIterable())
        self._write_error_test(OSError, BadList())
        self._write_error_test(OSError, [BadItem()])


    def test_write_bigfield(self):
        bigstring = "X" * 193
        self._write_test(
            [bigstring, bigstring],
            "%s,%s" % (bigstring, bigstring),
        )


    def test_write_quoting(self):
        self._write_test(["a", 1, "p,q"], 'a,1,"p,q"')
        self._write_error_test(
            csv.Error,
            ["a", 1, "p,q"],
            quoting=csv.QUOTE_NONE,
        )
        self._write_test(
            ["a", 1, "p,q"],
            'a,1,"p,q"',
            quoting=csv.QUOTE_MINIMAL,
        )
        self._write_test(
            ["a", 1, "p,q"],
            '"a",1,"p,q"',
            quoting=csv.QUOTE_NONNUMERIC,
        )
        self._write_test(
            ["a", 1, "p,q"],
            '"a","1","p,q"',
            quoting=csv.QUOTE_ALL,
        )
        self._write_test(
            ["a\nb", 1],
            '"a\nb","1"',
            quoting=csv.QUOTE_ALL,
        )


    def test_write_escape(self):
        self._write_test(["a", 1, "p,q"], 'a,1,"p,q"', escapechar="\\")
        self._write_error_test(
            csv.Error,
            ["a", 1, 'p,"q"'],
            escapechar=None,
            doublequote=False,
        )
        self._write_test(
            ["a", 1, 'p,"q"'],
            'a,1,"p,\\"q\\""',
            escapechar="\\",
            doublequote=False,
        )
        self._write_test(
            ['"'],
            '""""',
            escapechar="\\",
            quoting=csv.QUOTE_MINIMAL,
        )
        self._write_test(
            ['"'],
            '\\"',
            escapechar="\\",
            quoting=csv.QUOTE_MINIMAL,
            doublequote=False,
        )
        self._write_test(
            ['"'],
            '\\"',
            escapechar="\\",
            quoting=csv.QUOTE_NONE,
        )
        self._write_test(
            ["a", 1, "p,q"],
            "a,1,p\\,q",
            escapechar="\\",
            quoting=csv.QUOTE_NONE,
        )
        self._write_test(
            ["\\", "a"],
            "\\\\,a",
            escapechar="\\",
            quoting=csv.QUOTE_NONE,
        )
        self._write_test(
            ["\\", "a"],
            "\\\\,a",
            escapechar="\\",
            quoting=csv.QUOTE_MINIMAL,
        )
        self._write_test(
            ["\\", "a"],
            '"\\\\","a"',
            escapechar="\\",
            quoting=csv.QUOTE_ALL,
        )
        self._write_test(
            ["\\ ", "a"],
            "\\\\ ,a",
            escapechar="\\",
            quoting=csv.QUOTE_MINIMAL,
        )
        self._write_test(
            ["\\,", "a"],
            "\\\\\\,,a",
            escapechar="\\",
            quoting=csv.QUOTE_NONE,
        )
        self._write_test(
            [",\\", "a"],
            '",\\\\",a',
            escapechar="\\",
            quoting=csv.QUOTE_MINIMAL,
        )
        self._write_test(
            ["C\\", "6", "7", 'X"'],
            'C\\\\,6,7,"X"""',
            escapechar="\\",
            quoting=csv.QUOTE_MINIMAL,
        )


    def test_write_lineterminator(self):
        for lineterminator in ("\r\n", "\n", "\r", "!@#", "\0"):
            with self.subTest(lineterminator=lineterminator):
                with StringIO() as sio:
                    writer = csv.writer(sio, lineterminator=lineterminator)
                    writer.writerow(["a", "b"])
                    writer.writerow([1, 2])
                    writer.writerow(["\r", "\n"])
                    self.assertTrue(sio.getvalue() == (
                        "a,b"
                        + lineterminator
                        + "1,2"
                        + lineterminator
                        + '"\r","\n"'
                        + lineterminator
                    ))


    def test_write_iterable(self):
        self._write_test(iter(["a", 1, "p,q"]), 'a,1,"p,q"')
        self._write_test(iter(["a", 1, None]), "a,1,")
        self._write_test(iter([]), "")
        self._write_test(iter([None]), '""')
        self._write_error_test(
            csv.Error,
            iter([None]),
            quoting=csv.QUOTE_NONE,
        )
        self._write_test(iter([None, None]), ",")


    def test_writerows(self):
        class BrokenFile:
            def write(self, buffer):
                raise OSError

        writer = csv.writer(BrokenFile())
        self.assertRaises(OSError, writer.writerows, [["a"]])

        with TemporaryFile() as fileobj:
            writer = csv.writer(fileobj)
            self.assertRaises(TypeError, writer.writerows, None)
            writer.writerows([["a", "b"], ["c", "d"]])
            fileobj.seek(0)
            self.assertTrue(fileobj.read() == "a,b\r\nc,d\r\n")


    def test_writerows_with_none(self):
        with TemporaryFile() as fileobj:
            writer = csv.writer(fileobj)
            writer.writerows([["a", None], [None, "d"]])
            fileobj.seek(0)
            self.assertTrue(fileobj.read() == "a,\r\n,d\r\n")

        with TemporaryFile() as fileobj:
            writer = csv.writer(fileobj)
            writer.writerows([[None], ["a"]])
            fileobj.seek(0)
            self.assertTrue(fileobj.read() == '""\r\na\r\n')

        with TemporaryFile() as fileobj:
            writer = csv.writer(fileobj)
            writer.writerows([["a"], [None]])
            fileobj.seek(0)
            self.assertTrue(fileobj.read() == 'a\r\n""\r\n')


    def test_write_empty_fields(self):
        self._write_test((), "")
        self._write_test([""], '""')
        self._write_error_test(csv.Error, [""], quoting=csv.QUOTE_NONE)
        self._write_test([None], '""')
        self._write_error_test(csv.Error, [None], quoting=csv.QUOTE_NONE)
        self._write_test(["", ""], ",")
        self._write_test([None, None], ",")


    def test_write_empty_fields_space_delimiter(self):
        self._write_test(
            [""],
            '""',
            delimiter=" ",
            skipinitialspace=False,
        )
        self._write_test(
            [""],
            '""',
            delimiter=" ",
            skipinitialspace=True,
        )
        self._write_test(
            [None],
            '""',
            delimiter=" ",
            skipinitialspace=False,
        )
        self._write_test(
            [None],
            '""',
            delimiter=" ",
            skipinitialspace=True,
        )

        self._write_test(
            ["", ""],
            " ",
            delimiter=" ",
            skipinitialspace=False,
        )
        self._write_test(
            ["", ""],
            '"" ""',
            delimiter=" ",
            skipinitialspace=True,
        )
        self._write_test(
            [None, None],
            " ",
            delimiter=" ",
            skipinitialspace=False,
        )
        self._write_test(
            [None, None],
            '"" ""',
            delimiter=" ",
            skipinitialspace=True,
        )

        self._write_test(
            ["", ""],
            " ",
            delimiter=" ",
            skipinitialspace=False,
            quoting=csv.QUOTE_NONE,
        )
        self._write_error_test(
            csv.Error,
            ["", ""],
            delimiter=" ",
            skipinitialspace=True,
            quoting=csv.QUOTE_NONE,
        )

        self._write_test(
            [None, None],
            " ",
            delimiter=" ",
            skipinitialspace=False,
            quoting=csv.QUOTE_NONE,
        )
        self._write_error_test(
            csv.Error,
            [None, None],
            delimiter=" ",
            skipinitialspace=True,
            quoting=csv.QUOTE_NONE,
        )


    def test_writerows_errors(self):
        class BadIterable:
            def __iter__(self):
                raise OSError

        with TemporaryFile() as fileobj:
            writer = csv.writer(fileobj)
            self.assertRaises(TypeError, writer.writerows, None)
            self.assertRaises(OSError, writer.writerows, BadIterable())


    def test_read_oddinputs(self):
        self._read_test([], [])
        self._read_test([""], [[]])
        self.assertRaises(
            csv.Error,
            self._read_test,
            ['"ab"c'],
            None,
            strict=1,
        )
        self._read_test(['"ab"c'], [["abc"]], doublequote=0)
        self.assertRaises(csv.Error, self._read_test, [b"abc"], None)


    def test_read_eol(self):
        self._read_test(["a,b", "c,d"], [["a", "b"], ["c", "d"]])
        self._read_test(["a,b\n", "c,d\n"], [["a", "b"], ["c", "d"]])
        self._read_test(
            ["a,b\r\n", "c,d\r\n"],
            [["a", "b"], ["c", "d"]],
        )
        self._read_test(["a,b\r", "c,d\r"], [["a", "b"], ["c", "d"]])

        self.assertRaises(csv.Error, next, csv.reader(["a,b\rc,d"]))
        self.assertRaises(csv.Error, next, csv.reader(["a,b\nc,d"]))
        self.assertRaises(csv.Error, next, csv.reader(["a,b\r\nc,d"]))


    def test_read_eof(self):
        self._read_test(['a,"'], [["a", ""]])
        self._read_test(['"a'], [["a"]])
        self._read_test(["^"], [["\n"]], escapechar="^")
        self.assertRaises(csv.Error, self._read_test, ['a,"'], [], strict=True)
        self.assertRaises(csv.Error, self._read_test, ['"a'], [], strict=True)
        self.assertRaises(
            csv.Error,
            self._read_test,
            ["^"],
            [],
            escapechar="^",
            strict=True,
        )


    def test_read_nul(self):
        self._read_test(["\0"], [["\0"]])
        self._read_test(["a,\0b,c"], [["a", "\0b", "c"]])
        self._read_test(["a,b\0,c"], [["a", "b\0", "c"]])
        self._read_test(
            ["a,b\\\0,c"],
            [["a", "b\0", "c"]],
            escapechar="\\",
        )
        self._read_test(['a,"\0b",c'], [["a", "\0b", "c"]])


    def test_read_delimiter(self):
        self._read_test(["a,b,c"], [["a", "b", "c"]])
        self._read_test(["a;b;c"], [["a", "b", "c"]], delimiter=";")
        self._read_test(["a\0b\0c"], [["a", "b", "c"]], delimiter="\0")


    def test_read_escape(self):
        self._read_test(["a,\\b,c"], [["a", "b", "c"]], escapechar="\\")
        self._read_test(["a,b\\,c"], [["a", "b,c"]], escapechar="\\")
        self._read_test(['a,"b\\,c"'], [["a", "b,c"]], escapechar="\\")
        self._read_test(['a,"b,\\c"'], [["a", "b,c"]], escapechar="\\")
        self._read_test(['a,"b,c\\""'], [["a", 'b,c"']], escapechar="\\")
        self._read_test(['a,"b,c"\\'], [["a", "b,c\\"]], escapechar="\\")
        self._read_test(["a,^b,c"], [["a", "b", "c"]], escapechar="^")
        self._read_test(["a,\0b,c"], [["a", "b", "c"]], escapechar="\0")
        self._read_test(["a,\\b,c"], [["a", "\\b", "c"]], escapechar=None)
        self._read_test(["a,\\b,c"], [["a", "\\b", "c"]])


    def test_read_quoting(self):
        self._read_test(['1,",3,",5'], [["1", ",3,", "5"]])
        self._read_test(
            ['1,",3,",5'],
            [["1", '"', "3", '"', "5"]],
            quotechar=None,
            escapechar="\\",
            quoting=csv.QUOTE_NONE,
        )
        self._read_test(
            ['1,",3,",5'],
            [["1", '"', "3", '"', "5"]],
            quoting=csv.QUOTE_NONE,
            escapechar="\\",
        )
        self._read_test(
            [',3,"5",7.3, 9'],
            [["", 3, "5", 7.3, 9]],
            quoting=csv.QUOTE_NONNUMERIC,
        )

        self._read_test([',,"",'], [["", "", "", ""]])
        self._read_test(
            [',,"",'],
            [["", "", "", ""]],
            quoting=csv.QUOTE_NONNUMERIC,
        )

        self._read_test(['"a\nb", 7'], [["a\nb", " 7"]])
        self.assertRaises(
            ValueError,
            self._read_test,
            ["abc,3"],
            [[]],
            quoting=csv.QUOTE_NONNUMERIC,
        )
        self._read_test(
            ["1,@,3,@,5"],
            [["1", ",3,", "5"]],
            quotechar="@",
        )
        self._read_test(
            ["1,\0,3,\0,5"],
            [["1", ",3,", "5"]],
            quotechar="\0",
        )
        self._read_test(
            ["1\\.5,\\.5,.5"],
            [[1.5, 0.5, 0.5]],
            quoting=csv.QUOTE_NONNUMERIC,
            escapechar="\\",
        )


    def test_read_skipinitialspace(self):
        self._read_test(
            ["no space, space,  spaces,\ttab"],
            [["no space", "space", "spaces", "\ttab"]],
            skipinitialspace=True,
        )
        self._read_test(
            [" , , "],
            [["", "", ""]],
            skipinitialspace=True,
        )


    def test_read_space_delimiter(self):
        self._read_test(
            ["a   b", "  a  ", "  ", ""],
            [
                ["a", "", "", "b"],
                ["", "", "a", "", ""],
                ["", "", ""],
                [],
            ],
            delimiter=" ",
            skipinitialspace=False,
        )
        self._read_test(
            ["a   b", "  a  ", "  ", ""],
            [["a", "b"], ["a", ""], [""], []],
            delimiter=" ",
            skipinitialspace=True,
        )


    def test_read_bigfield(self):
        limit = csv.field_size_limit()
        try:
            size = 257
            bigstring = "X" * size
            bigline = "%s,%s" % (bigstring, bigstring)
            self._read_test([bigline], [[bigstring, bigstring]])
            csv.field_size_limit(size)
            self._read_test([bigline], [[bigstring, bigstring]])
            self.assertTrue(csv.field_size_limit() == size)
            csv.field_size_limit(size - 1)
            self.assertRaises(csv.Error, self._read_test, [bigline], [])
            self.assertRaises(TypeError, csv.field_size_limit, None)
            self.assertRaises(TypeError, csv.field_size_limit, 1, None)
        finally:
            csv.field_size_limit(limit)


    def test_read_linenum(self):
        reader = csv.reader(["line,1", "line,2", "line,3"])
        self.assertTrue(reader.line_num == 0)
        next(reader)
        self.assertTrue(reader.line_num == 1)
        next(reader)
        self.assertTrue(reader.line_num == 2)
        next(reader)
        self.assertTrue(reader.line_num == 3)
        self.assertRaises(StopIteration, next, reader)
        self.assertTrue(reader.line_num == 3)


    def test_roundtrip_quoteed_newlines(self):
        rows = [
            ["\na", "b\nc", "d\n"],
            ["\re", "f\rg", "h\r"],
            ["\r\ni", "j\r\nk", "l\r\n"],
            ["\n\rm", "n\n\ro", "p\n\r"],
            ["\r\rq", "r\r\rs", "t\r\r"],
            ["\n\nu", "v\n\nw", "x\n\n"],
        ]
        for lineterminator in ("\r\n", "\n", "\r"):
            with self.subTest(lineterminator=lineterminator):
                with TemporaryFile() as fileobj:
                    writer = csv.writer(fileobj, lineterminator=lineterminator)
                    writer.writerows(rows)
                    fileobj.seek(0)
                    index = 0
                    for row in csv.reader(fileobj):
                        self.assertTrue(row == rows[index])
                        index += 1


    def test_roundtrip_escaped_unquoted_newlines(self):
        rows = [
            ["\na", "b\nc", "d\n"],
            ["\re", "f\rg", "h\r"],
            ["\r\ni", "j\r\nk", "l\r\n"],
            ["\n\rm", "n\n\ro", "p\n\r"],
            ["\r\rq", "r\r\rs", "t\r\r"],
            ["\n\nu", "v\n\nw", "x\n\n"],
        ]
        for lineterminator in ("\r\n", "\n", "\r"):
            with self.subTest(lineterminator=lineterminator):
                with TemporaryFile() as fileobj:
                    writer = csv.writer(
                        fileobj,
                        lineterminator=lineterminator,
                        quoting=csv.QUOTE_NONE,
                        escapechar="\\",
                    )
                    writer.writerows(rows)
                    fileobj.seek(0)
                    index = 0
                    for row in csv.reader(
                        fileobj,
                        quoting=csv.QUOTE_NONE,
                        escapechar="\\",
                    ):
                        self.assertTrue(row == rows[index])
                        index += 1


# TestDialectRegistry -- portable dialect behavior only


class TestDialectRegistry(unittest.TestCase):
    def test_space_dialect(self):
        class space(csv.excel):
            delimiter = " "
            quoting = csv.QUOTE_NONE
            escapechar = "\\"

        with TemporaryFile() as fileobj:
            fileobj.write("abc   def\nc1ccccc1 benzene\n")
            fileobj.seek(0)
            reader = csv.reader(fileobj, dialect=space())
            self.assertTrue(next(reader) == ["abc", "", "", "def"])
            self.assertTrue(next(reader) == ["c1ccccc1", "benzene"])


    def test_dialect_apply(self):
        class testA(csv.excel):
            delimiter = "\t"

        class testB(csv.excel):
            delimiter = ":"

        class testUni(csv.excel):
            delimiter = "\u039b"

        class unspecified:
            pass

        def compare_dialect_123(expected, *writeargs, **kwwriteargs):
            with TemporaryFile() as fileobj:
                writer = csv.writer(fileobj, *writeargs, **kwwriteargs)
                writer.writerow([1, 2, 3])
                fileobj.seek(0)
                self.assertTrue(fileobj.read() == expected)

        compare_dialect_123("1,2,3\r\n")
        compare_dialect_123("1,2,3\r\n", dialect=unspecified)
        compare_dialect_123("1\t2\t3\r\n", testA)
        compare_dialect_123("1:2:3\r\n", dialect=testB())
        compare_dialect_123("1;2;3\r\n", dialect=testA, delimiter=";")
        compare_dialect_123("1\u039b2\u039b3\r\n", dialect=testUni)


# TestDialectExcel


class TestCsvBase(unittest.TestCase):
    """Shared reader and writer assertions for dialect tests."""

    def readerAssertEqual(self, input_text, expected_result, dialect=None):
        if dialect is None:
            dialect = self.dialect
        with TemporaryFile() as fileobj:
            fileobj.write(input_text)
            fileobj.seek(0)
            reader = csv.reader(fileobj, dialect=dialect)
            self.assertEqual(list(reader), expected_result)

    def writerAssertEqual(self, input_rows, expected_result, dialect=None):
        if dialect is None:
            dialect = self.dialect
        with TemporaryFile() as fileobj:
            csv.writer(fileobj, dialect=dialect).writerows(input_rows)
            fileobj.seek(0)
            self.assertEqual(fileobj.read(), expected_result)


class TestDialectExcel(TestCsvBase):
    dialect = "excel"

    def test_single(self):
        self.readerAssertEqual("abc", [["abc"]], "excel")


    def test_simple(self):
        self.readerAssertEqual(
            "1,2,3,4,5", [["1", "2", "3", "4", "5"]], "excel"
        )


    def test_blankline(self):
        self.readerAssertEqual("", [], "excel")


    def test_empty_fields(self):
        self.readerAssertEqual(",", [["", ""]], "excel")


    def test_singlequoted(self):
        self.readerAssertEqual('""', [[""]], "excel")


    def test_singlequoted_left_empty(self):
        self.readerAssertEqual('"",', [["", ""]], "excel")


    def test_singlequoted_right_empty(self):
        self.readerAssertEqual(',""', [["", ""]], "excel")


    def test_single_quoted_quote(self):
        self.readerAssertEqual('""""', [['"']], "excel")


    def test_quoted_quotes(self):
        self.readerAssertEqual('""""""', [['""']], "excel")


    def test_inline_quote(self):
        self.readerAssertEqual('a""b', [['a""b']], "excel")


    def test_inline_quotes(self):
        self.readerAssertEqual('a"b"c', [['a"b"c']], "excel")


    def test_quotes_and_more(self):
        self.readerAssertEqual('"a"b', [["ab"]], "excel")


    def test_lone_quote(self):
        self.readerAssertEqual('a"b', [['a"b']], "excel")


    def test_quote_and_quote(self):
        self.readerAssertEqual('"a" "b"', [['a "b"']], "excel")


    def test_space_and_quote(self):
        self.readerAssertEqual(' "a"', [[' "a"']], "excel")


    def test_quoted(self):
        self.readerAssertEqual(
            '1,2,3,"I think, therefore I am",5,6',
            [["1", "2", "3", "I think, therefore I am", "5", "6"]],
            "excel",
        )


    def test_quoted_quote(self):
        self.readerAssertEqual(
            '1,2,3,"""I see,"" said the blind man",'
            '"as he picked up his hammer and saw"',
            [
                [
                    "1",
                    "2",
                    "3",
                    '"I see," said the blind man',
                    "as he picked up his hammer and saw",
                ]
            ],
            "excel",
        )


    def test_quoted_nl(self):
        input_text = (
            '1,2,3,"""I see,""\n'
            'said the blind man","as he picked up his\n'
            'hammer and saw"\n'
            "9,8,7,6"
        )
        self.readerAssertEqual(
            input_text,
            [
                [
                    "1",
                    "2",
                    "3",
                    '"I see,"\nsaid the blind man',
                    "as he picked up his\nhammer and saw",
                ],
                ["9", "8", "7", "6"],
            ],
            "excel",
        )


    def test_dubious_quote(self):
        self.readerAssertEqual('12,12,1",', [["12", "12", '1"', ""]], "excel")


    def test_null(self):
        self.writerAssertEqual([], "", "excel")


    def test_single_writer(self):
        self.writerAssertEqual([["abc"]], "abc\r\n", "excel")


    def test_simple_writer(self):
        self.writerAssertEqual([[1, 2, "abc", 3, 4]], "1,2,abc,3,4\r\n", "excel")


    def test_quotes(self):
        self.writerAssertEqual(
            [[1, 2, 'a"bc"', 3, 4]], '1,2,"a""bc""",3,4\r\n', "excel"
        )


    def test_quote_fieldsep(self):
        self.writerAssertEqual([["abc,def"]], '"abc,def"\r\n', "excel")


    def test_newlines(self):
        self.writerAssertEqual([[1, 2, "a\nbc", 3, 4]], '1,2,"a\nbc",3,4\r\n', "excel")


class EscapedExcel(csv.excel):
    quoting = csv.QUOTE_NONE
    escapechar = "\\"


# TestEscapedExcel


class TestEscapedExcel(TestCsvBase):
    dialect = EscapedExcel()

    def test_escape_fieldsep(self):
        self.writerAssertEqual([["abc,def"]], "abc\\,def\r\n", EscapedExcel())


    def test_read_escape_fieldsep(self):
        self.readerAssertEqual("abc\\,def\r\n", [["abc,def"]], EscapedExcel())


class UnixDialect(csv.excel):
    quotechar = '"'
    doublequote = True
    skipinitialspace = False
    lineterminator = "\n"
    quoting = csv.QUOTE_ALL


# TestDialectUnix -- the unsupported registry name is replaced by a class.


class TestDialectUnix(TestCsvBase):
    dialect = UnixDialect()

    def test_simple_writer(self):
        self.writerAssertEqual(
            [[1, "abc def", "abc"]], '"1","abc def","abc"\n', UnixDialect()
        )


    def test_simple_reader(self):
        self.readerAssertEqual(
            '"1","abc def","abc"\n', [["1", "abc def", "abc"]], UnixDialect()
        )


class QuotedEscapedExcel(csv.excel):
    quoting = csv.QUOTE_NONNUMERIC
    escapechar = "\\"


# TestQuotedEscapedExcel


class TestQuotedEscapedExcel(TestCsvBase):
    dialect = QuotedEscapedExcel()

    def test_write_escape_fieldsep(self):
        self.writerAssertEqual(
            [["abc,def"]], '"abc,def"\r\n', QuotedEscapedExcel()
        )


    def test_read_escape_fieldsep(self):
        self.readerAssertEqual(
            '"abc\\,def"\r\n', [["abc,def"]], QuotedEscapedExcel()
        )


# TestDictFields


class TestDictFields(unittest.TestCase):
    def test_writeheader_return_value(self):
        with TemporaryFile("w+", encoding="utf-8", newline="") as fileobj:
            writer = csv.DictWriter(fileobj, fieldnames=["f1", "f2", "f3"])
            writeheader_return_value = writer.writeheader()
            self.assertTrue(writeheader_return_value == 10)


    def test_write_simple_dict(self):
        with TemporaryFile("w+", encoding="utf-8", newline="") as fileobj:
            writer = csv.DictWriter(fileobj, fieldnames=["f1", "f2", "f3"])
            writer.writeheader()
            fileobj.seek(0)
            self.assertTrue(fileobj.readline() == "f1,f2,f3\r\n")
            writer.writerow({"f1": 10, "f3": "abc"})
            fileobj.seek(0)
            fileobj.readline()  # header
            self.assertTrue(fileobj.read() == "10,,abc\r\n")


    def test_write_multiple_dict_rows(self):
        fileobj = StringIO()
        writer = csv.DictWriter(fileobj, fieldnames=["f1", "f2", "f3"])
        writer.writeheader()
        self.assertTrue(fileobj.getvalue() == "f1,f2,f3\r\n")
        writer.writerows(
            [
                {"f1": 1, "f2": "abc", "f3": "f"},
                {"f1": 2, "f2": 5, "f3": "xyz"},
            ]
        )
        self.assertTrue(fileobj.getvalue() == "f1,f2,f3\r\n1,abc,f\r\n2,5,xyz\r\n")


    def test_write_no_fields(self):
        fileobj = StringIO()
        self.assertRaises(TypeError, csv.DictWriter, fileobj)


    def test_write_fields_not_in_fieldnames(self):
        with TemporaryFile("w+", encoding="utf-8", newline="") as fileobj:
            writer = csv.DictWriter(fileobj, fieldnames=["f1", "f2", "f3"])
            # Of special note is the non-string key (issue 19449).
            self.assertRaises(
                ValueError,
                writer.writerow,
                {"f4": 10, "f2": "spam", 1: "abc"},
            )


    def test_typo_in_extrasaction_raises_error(self):
        fileobj = StringIO()
        self.assertRaises(
            ValueError,
            csv.DictWriter,
            fileobj,
            ["f1", "f2"],
            extrasaction="raised",
        )


    def test_write_field_not_in_field_names_raise(self):
        fileobj = StringIO()
        writer = csv.DictWriter(fileobj, ["f1", "f2"], extrasaction="raise")
        dictrow = {"f0": 0, "f1": 1, "f2": 2, "f3": 3}
        self.assertRaises(ValueError, csv.DictWriter.writerow, writer, dictrow)

        # See bpo-44512 (differently cased "raise" must not mean "ignore").
        writer = csv.DictWriter(fileobj, ["f1", "f2"], extrasaction="RAISE")
        self.assertRaises(ValueError, csv.DictWriter.writerow, writer, dictrow)


    def test_write_field_not_in_field_names_ignore(self):
        fileobj = StringIO()
        writer = csv.DictWriter(fileobj, ["f1", "f2"], extrasaction="ignore")
        dictrow = {"f0": 0, "f1": 1, "f2": 2, "f3": 3}
        csv.DictWriter.writerow(writer, dictrow)
        self.assertTrue(fileobj.getvalue() == "1,2\r\n")

        # bpo-44512
        writer = csv.DictWriter(fileobj, ["f1", "f2"], extrasaction="IGNORE")
        csv.DictWriter.writerow(writer, dictrow)


    def test_dict_reader_fieldnames_accepts_iter(self):
        fieldnames = ["a", "b", "c"]
        fileobj = StringIO()
        reader = csv.DictReader(fileobj, iter(fieldnames))
        self.assertTrue(reader.fieldnames == fieldnames)


    def test_dict_reader_fieldnames_accepts_list(self):
        fieldnames = ["a", "b", "c"]
        fileobj = StringIO()
        reader = csv.DictReader(fileobj, fieldnames)
        self.assertTrue(reader.fieldnames == fieldnames)


    def test_dict_reader_set_fieldnames(self):
        fieldnames = ["a", "b", "c"]
        fileobj = StringIO()
        reader = csv.DictReader(fileobj)
        self.assertTrue(reader.fieldnames is None)
        reader.fieldnames = fieldnames
        self.assertTrue(reader.fieldnames == fieldnames)


    def test_dict_writer_fieldnames_rejects_iter(self):
        fieldnames = ["a", "b", "c"]
        fileobj = StringIO()
        writer = csv.DictWriter(fileobj, iter(fieldnames))
        self.assertTrue(writer.fieldnames == fieldnames)


    def test_dict_writer_fieldnames_accepts_list(self):
        fieldnames = ["a", "b", "c"]
        fileobj = StringIO()
        writer = csv.DictWriter(fileobj, fieldnames)
        self.assertTrue(writer.fieldnames == fieldnames)


    def test_dict_reader_fieldnames_is_optional(self):
        fileobj = StringIO()
        reader = csv.DictReader(fileobj, fieldnames=None)
        self.assertTrue(reader.fieldnames is None)


    def test_read_dict_fields(self):
        with TemporaryFile("w+", encoding="utf-8") as fileobj:
            fileobj.write("1,2,abc\r\n")
            fileobj.seek(0)
            reader = csv.DictReader(fileobj, fieldnames=["f1", "f2", "f3"])
            self.assertTrue(next(reader) == {"f1": "1", "f2": "2", "f3": "abc"})


    def test_read_dict_no_fieldnames(self):
        with TemporaryFile("w+", encoding="utf-8") as fileobj:
            fileobj.write("f1,f2,f3\r\n1,2,abc\r\n")
            fileobj.seek(0)
            reader = csv.DictReader(fileobj)
            self.assertTrue(next(reader) == {"f1": "1", "f2": "2", "f3": "abc"})
            self.assertTrue(reader.fieldnames == ["f1", "f2", "f3"])


    # Two test cases ensure existing ways of implicitly setting fieldnames keep
    # working. Both arise from discussion in issue3436.
    def test_read_dict_fieldnames_from_file(self):
        with TemporaryFile("w+", encoding="utf-8") as fileobj:
            fileobj.write("f1,f2,f3\r\n1,2,abc\r\n")
            fileobj.seek(0)
            reader = csv.DictReader(
                fileobj,
                fieldnames=next(csv.reader(fileobj)),
            )
            self.assertTrue(reader.fieldnames == ["f1", "f2", "f3"])
            self.assertTrue(next(reader) == {"f1": "1", "f2": "2", "f3": "abc"})


    def test_read_dict_fieldnames_chain(self):
        with TemporaryFile("w+", encoding="utf-8") as fileobj:
            fileobj.write("f1,f2,f3\r\n1,2,abc\r\n")
            fileobj.seek(0)
            reader = csv.DictReader(fileobj)
            first = next(reader)
            self.assertTrue(reader.fieldnames == ["f1", "f2", "f3"])
            self.assertTrue(first == {"f1": "1", "f2": "2", "f3": "abc"})
            for row in reader:
                self.assertTrue(reader.fieldnames == ["f1", "f2", "f3"])
                self.assertTrue(row == {"f1": "1", "f2": "2", "f3": "abc"})


    def test_read_long(self):
        with TemporaryFile("w+", encoding="utf-8") as fileobj:
            fileobj.write("1,2,abc,4,5,6\r\n")
            fileobj.seek(0)
            reader = csv.DictReader(fileobj, fieldnames=["f1", "f2"])
            self.assertTrue(next(reader) == {
                "f1": "1",
                "f2": "2",
                None: ["abc", "4", "5", "6"],
            })


    def test_read_long_with_rest(self):
        with TemporaryFile("w+", encoding="utf-8") as fileobj:
            fileobj.write("1,2,abc,4,5,6\r\n")
            fileobj.seek(0)
            reader = csv.DictReader(
                fileobj,
                fieldnames=["f1", "f2"],
                restkey="_rest",
            )
            self.assertTrue(next(reader) == {
                "f1": "1",
                "f2": "2",
                "_rest": ["abc", "4", "5", "6"],
            })


    def test_read_long_with_rest_no_fieldnames(self):
        with TemporaryFile("w+", encoding="utf-8") as fileobj:
            fileobj.write("f1,f2\r\n1,2,abc,4,5,6\r\n")
            fileobj.seek(0)
            reader = csv.DictReader(fileobj, restkey="_rest")
            self.assertTrue(reader.fieldnames == ["f1", "f2"])
            self.assertTrue(next(reader) == {
                "f1": "1",
                "f2": "2",
                "_rest": ["abc", "4", "5", "6"],
            })


    def test_read_short(self):
        with TemporaryFile("w+", encoding="utf-8") as fileobj:
            fileobj.write("1,2,abc,4,5,6\r\n1,2,abc\r\n")
            fileobj.seek(0)
            reader = csv.DictReader(
                fileobj,
                fieldnames="1 2 3 4 5 6".split(),
                restval="DEFAULT",
            )
            self.assertTrue(next(reader) == {
                "1": "1",
                "2": "2",
                "3": "abc",
                "4": "4",
                "5": "5",
                "6": "6",
            })
            self.assertTrue(next(reader) == {
                "1": "1",
                "2": "2",
                "3": "abc",
                "4": "DEFAULT",
                "5": "DEFAULT",
                "6": "DEFAULT",
            })


    def test_read_multi(self):
        sample = [
            "2147483648,43.0e12,17,abc,def\r\n",
            "147483648,43.0e2,17,abc,def\r\n",
            "47483648,43.0,170,abc,def\r\n",
        ]

        reader = csv.DictReader(
            sample,
            fieldnames="i1 float i2 s1 s2".split(),
        )
        self.assertTrue(next(reader) == {
            "i1": "2147483648",
            "float": "43.0e12",
            "i2": "17",
            "s1": "abc",
            "s2": "def",
        })


    def test_read_with_blanks(self):
        reader = csv.DictReader(
            ["1,2,abc,4,5,6\r\n", "\r\n", "1,2,abc,4,5,6\r\n"],
            fieldnames="1 2 3 4 5 6".split(),
        )
        self.assertTrue(next(reader) == {
            "1": "1",
            "2": "2",
            "3": "abc",
            "4": "4",
            "5": "5",
            "6": "6",
        })
        self.assertTrue(next(reader) == {
            "1": "1",
            "2": "2",
            "3": "abc",
            "4": "4",
            "5": "5",
            "6": "6",
        })


    def test_read_semi_sep(self):
        reader = csv.DictReader(
            ["1;2;abc;4;5;6\r\n"],
            fieldnames="1 2 3 4 5 6".split(),
            delimiter=";",
        )
        self.assertTrue(next(reader) == {
            "1": "1",
            "2": "2",
            "3": "abc",
            "4": "4",
            "5": "5",
            "6": "6",
        })


# TestDialectValidity


class TestDialectValidity(unittest.TestCase):
    def test_quoting(self):
        class mydialect(csv.Dialect):
            delimiter = ";"
            escapechar = "\\"
            doublequote = False
            skipinitialspace = True
            lineterminator = "\r\n"
            quoting = csv.QUOTE_NONE

        dialect = csv.reader([], mydialect).dialect
        self.assertTrue(dialect.quoting == csv.QUOTE_NONE)

        mydialect.quoting = None
        self.assertRaises((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)

        mydialect.quoting = 42
        self.assertRaises((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)

        mydialect.doublequote = True
        mydialect.quoting = csv.QUOTE_ALL
        mydialect.quotechar = '"'
        dialect = csv.reader([], mydialect).dialect
        self.assertTrue(dialect.quoting == csv.QUOTE_ALL)
        self.assertTrue(dialect.quotechar == '"')
        self.assertTrue(dialect.doublequote is True)

        for quotechar in ("", "''", 4):
            mydialect.quotechar = quotechar
            self.assertRaises((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)


    def test_delimiter(self):
        class mydialect(csv.Dialect):
            delimiter = ";"
            escapechar = "\\"
            doublequote = False
            skipinitialspace = True
            lineterminator = "\r\n"
            quoting = csv.QUOTE_NONE

        self.assertTrue(csv.reader([], mydialect).dialect.delimiter == ";")
        for delimiter in (":::", "", b",", 4, None):
            mydialect.delimiter = delimiter
            self.assertRaises((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)


    def test_escapechar(self):
        class mydialect(csv.Dialect):
            delimiter = ";"
            escapechar = "\\"
            doublequote = False
            skipinitialspace = True
            lineterminator = "\r\n"
            quoting = csv.QUOTE_NONE

        self.assertTrue(csv.reader([], mydialect).dialect.escapechar == "\\")
        for escapechar in ("", "**", b"*", 4):
            mydialect.escapechar = escapechar
            self.assertRaises((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)


    def test_lineterminator(self):
        class mydialect(csv.Dialect):
            delimiter = ";"
            escapechar = "\\"
            doublequote = False
            skipinitialspace = True
            lineterminator = "\r\n"
            quoting = csv.QUOTE_NONE

        self.assertTrue(csv.reader([], mydialect).dialect.lineterminator == "\r\n")
        mydialect.lineterminator = ":::"
        self.assertTrue(csv.reader([], mydialect).dialect.lineterminator == ":::")

        for lineterminator in (4, None):
            mydialect.lineterminator = lineterminator
            self.assertRaises((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)


    def test_invalid_chars(self):
        def create_invalid(field_name, value, **kwargs):
            class mydialect(csv.Dialect):
                delimiter = ","
                quoting = csv.QUOTE_ALL
                quotechar = '"'
                lineterminator = "\r\n"

            setattr(mydialect, field_name, value)
            for keyword, keyword_value in kwargs.items():
                setattr(mydialect, keyword, keyword_value)
            csv.reader([], mydialect)

        for field_name in ("delimiter", "escapechar", "quotechar"):
            with self.subTest(field_name=field_name):
                for value in ("", "abc", b"x", 5, "\n", "\r"):
                    self.assertRaises(
                        (csv.Error, TypeError, ValueError),
                        create_invalid,
                        field_name,
                        value,
                    )
                if field_name != "delimiter":
                    self.assertRaises(
                        (csv.Error, TypeError, ValueError),
                        create_invalid,
                        field_name,
                        " ",
                        skipinitialspace=True,
                    )


    def test_dialect_getattr_non_attribute_error_propagates(self):
        class BadDialect:
            def __getattr__(self, name):
                raise RuntimeError("boom")

        self.assertRaises(RuntimeError, csv.reader, [], BadDialect())
        self.assertRaises(RuntimeError, csv.writer, StringIO(), BadDialect())


# TestUnicode


_UNICODE_NAMES = [
    "Martin von L\u00f6wis",
    "Marc Andr\u00e9 Lemburg",
    "Guido van Rossum",
    "Fran\u00e7ois Pinard",
]


class TestUnicode(unittest.TestCase):
    names = _UNICODE_NAMES

    def test_unicode_read(self):
        with TemporaryFile() as fileobj:
            fileobj.write(",".join(self.names) + "\r\n")
            fileobj.seek(0)
            reader = csv.reader(fileobj)
            self.assertTrue(list(reader) == [self.names])


    def test_unicode_write(self):
        with TemporaryFile() as fileobj:
            writer = csv.writer(fileobj)
            writer.writerow(_UNICODE_NAMES)
            expected = ",".join(_UNICODE_NAMES) + "\r\n"
            fileobj.seek(0)
            self.assertTrue(fileobj.read() == expected)


# KeyOrderingTest


class KeyOrderingTest(unittest.TestCase):
    def test_ordering_for_the_dict_reader_and_writer(self):
        count = 0
        for keys in _permutations("abcde"):
            with TemporaryFile() as fileobject:
                writer = csv.DictWriter(fileobject, keys)
                writer.writeheader()
                fileobject.seek(0)
                reader = csv.DictReader(fileobject)
                actual_keys = tuple(reader.fieldnames)
                self.assertTrue(keys == actual_keys)
            count += 1
        self.assertTrue(count == 120)


    def test_ordered_dict_reader(self):
        data = [
            "FirstName,LastName",
            "Eric,Idle",
            "Graham,Chapman,Over1,Over2",
            "",
            "Under1",
            "John,Cleese",
        ]

        self.assertTrue(list(csv.DictReader(data)) == [
            {"FirstName": "Eric", "LastName": "Idle"},
            {
                "FirstName": "Graham",
                "LastName": "Chapman",
                None: ["Over1", "Over2"],
            },
            {"FirstName": "Under1", "LastName": None},
            {"FirstName": "John", "LastName": "Cleese"},
        ])

        self.assertTrue(list(csv.DictReader(data, restkey="OtherInfo")) == [
            {"FirstName": "Eric", "LastName": "Idle"},
            {
                "FirstName": "Graham",
                "LastName": "Chapman",
                "OtherInfo": ["Over1", "Over2"],
            },
            {"FirstName": "Under1", "LastName": None},
            {"FirstName": "John", "LastName": "Cleese"},
        ])

        del data[0]
        self.assertTrue(list(csv.DictReader(data, fieldnames=["fname", "lname"])) == [
            {"fname": "Eric", "lname": "Idle"},
            {"fname": "Graham", "lname": "Chapman", None: ["Over1", "Over2"]},
            {"fname": "Under1", "lname": None},
            {"fname": "John", "lname": "Cleese"},
        ])


# MiscTestCase -- the portable Error subclassing check.


class MiscTestCase(unittest.TestCase):
    def test_subclassable(self):
        class Foo(csv.Error):
            pass

        self.assertTrue(issubclass(Foo, csv.Error))


if __name__ == "__main__":
    result = unittest.main()
    if not result.wasSuccessful():
        raise SystemExit(1)
