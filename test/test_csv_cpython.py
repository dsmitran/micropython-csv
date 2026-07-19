# Copyright (C) 2001 Python Software Foundation
#
# MicroPython adaptation of CPython's Lib/test/test_csv.py.  The source used
# for this port is retained at test_from_cpython/test_csv.py.  Test functions
# remain in source order and preserve their original class and method names.

import csv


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


def _raises(exception_type, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except exception_type:
        return
    raise AssertionError("expected an exception")


def _raises_any(exception_types, function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except exception_types:
        return
    raise AssertionError("expected an exception")


def _write_test(fields, expected, **kwargs):
    with TemporaryFile() as fileobj:
        writer = csv.writer(fileobj, **kwargs)
        writer.writerow(fields)
        fileobj.seek(0)
        assert fileobj.read() == expected + writer.dialect.lineterminator


def _write_error_test(exception_type, fields, **kwargs):
    with TemporaryFile() as fileobj:
        writer = csv.writer(fileobj, **kwargs)
        _raises(exception_type, writer.writerow, fields)
        fileobj.seek(0)
        assert fileobj.read() == ""


def _read_test(input_rows, expected, **kwargs):
    assert list(csv.reader(input_rows, **kwargs)) == expected


def _reader_assert_equal(input_text, expected, dialect):
    with TemporaryFile() as fileobj:
        fileobj.write(input_text)
        fileobj.seek(0)
        assert list(csv.reader(fileobj, dialect=dialect)) == expected


def _writer_assert_equal(input_rows, expected, dialect):
    with TemporaryFile() as fileobj:
        csv.writer(fileobj, dialect=dialect).writerows(input_rows)
        fileobj.seek(0)
        assert fileobj.read() == expected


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


def test_cpython_Test_Csv__test_reader_arg_valid():
    def test_arg_valid(ctor, arg):
        ctor(arg)
        _raises(TypeError, ctor)
        _raises(TypeError, ctor, None)
        _raises(TypeError, ctor, arg, bad_attr=0)
        _raises(TypeError, ctor, arg, delimiter="")
        _raises(TypeError, ctor, arg, escapechar="")
        _raises(TypeError, ctor, arg, quotechar="")
        _raises(TypeError, ctor, arg, delimiter="^^")
        _raises(TypeError, ctor, arg, escapechar="^^")
        _raises(TypeError, ctor, arg, quotechar="^^")
        _raises(csv.Error, ctor, arg, "foo")
        _raises(TypeError, ctor, arg, delimiter=None)
        _raises(TypeError, ctor, arg, delimiter=1)
        _raises(TypeError, ctor, arg, escapechar=1)
        _raises(TypeError, ctor, arg, quotechar=1)
        _raises(TypeError, ctor, arg, lineterminator=None)
        _raises(TypeError, ctor, arg, lineterminator=1)
        _raises(TypeError, ctor, arg, quoting=None)
        _raises(
            TypeError,
            ctor,
            arg,
            quoting=csv.QUOTE_ALL,
            quotechar="",
        )
        _raises(
            TypeError,
            ctor,
            arg,
            quoting=csv.QUOTE_ALL,
            quotechar=None,
        )
        _raises(
            TypeError,
            ctor,
            arg,
            quoting=csv.QUOTE_NONE,
            quotechar="",
        )
        _raises(ValueError, ctor, arg, delimiter="\n")
        _raises(ValueError, ctor, arg, escapechar="\n")
        _raises(ValueError, ctor, arg, quotechar="\n")
        _raises(ValueError, ctor, arg, delimiter="\r")
        _raises(ValueError, ctor, arg, escapechar="\r")
        _raises(ValueError, ctor, arg, quotechar="\r")
        ctor(arg, delimiter=" ")
        ctor(arg, escapechar=" ")
        ctor(arg, quotechar=" ")
        ctor(arg, delimiter="\t", skipinitialspace=True)
        ctor(arg, escapechar="\t", skipinitialspace=True)
        ctor(arg, quotechar="\t", skipinitialspace=True)
        ctor(arg, delimiter=" ", skipinitialspace=True)
        _raises(
            ValueError,
            ctor,
            arg,
            escapechar=" ",
            skipinitialspace=True,
        )
        _raises(
            ValueError,
            ctor,
            arg,
            quotechar=" ",
            skipinitialspace=True,
        )
        ctor(arg, delimiter="^")
        ctor(arg, escapechar="^")
        ctor(arg, quotechar="^")
        _raises(ValueError, ctor, arg, delimiter="^", escapechar="^")
        _raises(ValueError, ctor, arg, delimiter="^", quotechar="^")
        _raises(ValueError, ctor, arg, escapechar="^", quotechar="^")
        ctor(arg, delimiter="\x85")
        ctor(arg, escapechar="\x85")
        ctor(arg, quotechar="\x85")
        ctor(arg, lineterminator="\x85")
        _raises(
            ValueError,
            ctor,
            arg,
            delimiter="\x85",
            lineterminator="\x85",
        )
        _raises(
            ValueError,
            ctor,
            arg,
            escapechar="\x85",
            lineterminator="\x85",
        )
        _raises(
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
    _raises(OSError, csv.reader, BadIterable())


def test_cpython_Test_Csv__test_writer_arg_valid():
    def test_arg_valid(ctor, arg):
        ctor(arg)
        _raises(TypeError, ctor)
        _raises(TypeError, ctor, None)
        _raises(TypeError, ctor, arg, bad_attr=0)
        _raises(TypeError, ctor, arg, delimiter="")
        _raises(TypeError, ctor, arg, escapechar="")
        _raises(TypeError, ctor, arg, quotechar="")
        _raises(TypeError, ctor, arg, delimiter="^^")
        _raises(TypeError, ctor, arg, escapechar="^^")
        _raises(TypeError, ctor, arg, quotechar="^^")
        _raises(csv.Error, ctor, arg, "foo")
        _raises(TypeError, ctor, arg, delimiter=None)
        _raises(TypeError, ctor, arg, delimiter=1)
        _raises(TypeError, ctor, arg, escapechar=1)
        _raises(TypeError, ctor, arg, quotechar=1)
        _raises(TypeError, ctor, arg, lineterminator=None)
        _raises(TypeError, ctor, arg, lineterminator=1)
        _raises(TypeError, ctor, arg, quoting=None)
        _raises(
            TypeError,
            ctor,
            arg,
            quoting=csv.QUOTE_ALL,
            quotechar="",
        )
        _raises(
            TypeError,
            ctor,
            arg,
            quoting=csv.QUOTE_ALL,
            quotechar=None,
        )
        _raises(
            TypeError,
            ctor,
            arg,
            quoting=csv.QUOTE_NONE,
            quotechar="",
        )
        _raises(ValueError, ctor, arg, delimiter="\n")
        _raises(ValueError, ctor, arg, escapechar="\n")
        _raises(ValueError, ctor, arg, quotechar="\n")
        _raises(ValueError, ctor, arg, delimiter="\r")
        _raises(ValueError, ctor, arg, escapechar="\r")
        _raises(ValueError, ctor, arg, quotechar="\r")
        ctor(arg, delimiter=" ")
        ctor(arg, escapechar=" ")
        ctor(arg, quotechar=" ")
        ctor(arg, delimiter="\t", skipinitialspace=True)
        ctor(arg, escapechar="\t", skipinitialspace=True)
        ctor(arg, quotechar="\t", skipinitialspace=True)
        ctor(arg, delimiter=" ", skipinitialspace=True)
        _raises(
            ValueError,
            ctor,
            arg,
            escapechar=" ",
            skipinitialspace=True,
        )
        _raises(
            ValueError,
            ctor,
            arg,
            quotechar=" ",
            skipinitialspace=True,
        )
        ctor(arg, delimiter="^")
        ctor(arg, escapechar="^")
        ctor(arg, quotechar="^")
        _raises(ValueError, ctor, arg, delimiter="^", escapechar="^")
        _raises(ValueError, ctor, arg, delimiter="^", quotechar="^")
        _raises(ValueError, ctor, arg, escapechar="^", quotechar="^")
        ctor(arg, delimiter="\x85")
        ctor(arg, escapechar="\x85")
        ctor(arg, quotechar="\x85")
        ctor(arg, lineterminator="\x85")
        _raises(
            ValueError,
            ctor,
            arg,
            delimiter="\x85",
            lineterminator="\x85",
        )
        _raises(
            ValueError,
            ctor,
            arg,
            escapechar="\x85",
            lineterminator="\x85",
        )
        _raises(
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
    _raises(OSError, csv.writer, BadWriter())


def test_cpython_Test_Csv__test_reader_attrs():
    obj = csv.reader([])
    assert obj.dialect.delimiter == ","
    assert obj.dialect.doublequote is True
    assert obj.dialect.escapechar is None
    assert obj.dialect.lineterminator == "\r\n"
    assert obj.dialect.quotechar == '"'
    assert obj.dialect.quoting == csv.QUOTE_MINIMAL
    assert obj.dialect.skipinitialspace is False
    assert obj.dialect.strict is False


def test_cpython_Test_Csv__test_writer_attrs():
    obj = csv.writer(StringIO())
    assert obj.dialect.delimiter == ","
    assert obj.dialect.doublequote is True
    assert obj.dialect.escapechar is None
    assert obj.dialect.lineterminator == "\r\n"
    assert obj.dialect.quotechar == '"'
    assert obj.dialect.quoting == csv.QUOTE_MINIMAL
    assert obj.dialect.skipinitialspace is False
    assert obj.dialect.strict is False


def test_cpython_Test_Csv__test_reader_kw_attrs():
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
    assert obj.dialect.delimiter == ":"
    assert obj.dialect.doublequote is False
    assert obj.dialect.escapechar == "\\"
    assert obj.dialect.lineterminator == "\r"
    assert obj.dialect.quotechar == "*"
    assert obj.dialect.quoting == csv.QUOTE_NONE
    assert obj.dialect.skipinitialspace is True
    assert obj.dialect.strict is True


def test_cpython_Test_Csv__test_writer_kw_attrs():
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
    assert obj.dialect.delimiter == ":"
    assert obj.dialect.doublequote is False
    assert obj.dialect.escapechar == "\\"
    assert obj.dialect.lineterminator == "\r"
    assert obj.dialect.quotechar == "*"
    assert obj.dialect.quoting == csv.QUOTE_NONE
    assert obj.dialect.skipinitialspace is True
    assert obj.dialect.strict is True


def test_cpython_Test_Csv__test_reader_dialect_attrs():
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
    assert obj.dialect.delimiter == "-"
    assert obj.dialect.doublequote is False
    assert obj.dialect.escapechar == "^"
    assert obj.dialect.lineterminator == "$"
    assert obj.dialect.quotechar == "#"
    assert obj.dialect.quoting == csv.QUOTE_ALL
    assert obj.dialect.skipinitialspace is True
    assert obj.dialect.strict is False


def test_cpython_Test_Csv__test_writer_dialect_attrs():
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
    assert obj.dialect.delimiter == "-"
    assert obj.dialect.doublequote is False
    assert obj.dialect.escapechar == "^"
    assert obj.dialect.lineterminator == "$"
    assert obj.dialect.quotechar == "#"
    assert obj.dialect.quoting == csv.QUOTE_ALL
    assert obj.dialect.skipinitialspace is True
    assert obj.dialect.strict is False


def test_cpython_Test_Csv__test_write_arg_valid():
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

    _write_error_test((csv.Error, TypeError), None)
    _write_error_test(OSError, BadIterable())
    _write_error_test(OSError, BadList())
    _write_error_test(OSError, [BadItem()])


def test_cpython_Test_Csv__test_write_bigfield():
    bigstring = "X" * 193
    _write_test(
        [bigstring, bigstring],
        "%s,%s" % (bigstring, bigstring),
    )


def test_cpython_Test_Csv__test_write_quoting():
    _write_test(["a", 1, "p,q"], 'a,1,"p,q"')
    _write_error_test(
        csv.Error,
        ["a", 1, "p,q"],
        quoting=csv.QUOTE_NONE,
    )
    _write_test(
        ["a", 1, "p,q"],
        'a,1,"p,q"',
        quoting=csv.QUOTE_MINIMAL,
    )
    _write_test(
        ["a", 1, "p,q"],
        '"a",1,"p,q"',
        quoting=csv.QUOTE_NONNUMERIC,
    )
    _write_test(
        ["a", 1, "p,q"],
        '"a","1","p,q"',
        quoting=csv.QUOTE_ALL,
    )
    _write_test(
        ["a\nb", 1],
        '"a\nb","1"',
        quoting=csv.QUOTE_ALL,
    )


def test_cpython_Test_Csv__test_write_escape():
    _write_test(["a", 1, "p,q"], 'a,1,"p,q"', escapechar="\\")
    _write_error_test(
        csv.Error,
        ["a", 1, 'p,"q"'],
        escapechar=None,
        doublequote=False,
    )
    _write_test(
        ["a", 1, 'p,"q"'],
        'a,1,"p,\\"q\\""',
        escapechar="\\",
        doublequote=False,
    )
    _write_test(
        ['"'],
        '""""',
        escapechar="\\",
        quoting=csv.QUOTE_MINIMAL,
    )
    _write_test(
        ['"'],
        '\\"',
        escapechar="\\",
        quoting=csv.QUOTE_MINIMAL,
        doublequote=False,
    )
    _write_test(
        ['"'],
        '\\"',
        escapechar="\\",
        quoting=csv.QUOTE_NONE,
    )
    _write_test(
        ["a", 1, "p,q"],
        "a,1,p\\,q",
        escapechar="\\",
        quoting=csv.QUOTE_NONE,
    )
    _write_test(
        ["\\", "a"],
        "\\\\,a",
        escapechar="\\",
        quoting=csv.QUOTE_NONE,
    )
    _write_test(
        ["\\", "a"],
        "\\\\,a",
        escapechar="\\",
        quoting=csv.QUOTE_MINIMAL,
    )
    _write_test(
        ["\\", "a"],
        '"\\\\","a"',
        escapechar="\\",
        quoting=csv.QUOTE_ALL,
    )
    _write_test(
        ["\\ ", "a"],
        "\\\\ ,a",
        escapechar="\\",
        quoting=csv.QUOTE_MINIMAL,
    )
    _write_test(
        ["\\,", "a"],
        "\\\\\\,,a",
        escapechar="\\",
        quoting=csv.QUOTE_NONE,
    )
    _write_test(
        [",\\", "a"],
        '",\\\\",a',
        escapechar="\\",
        quoting=csv.QUOTE_MINIMAL,
    )
    _write_test(
        ["C\\", "6", "7", 'X"'],
        'C\\\\,6,7,"X"""',
        escapechar="\\",
        quoting=csv.QUOTE_MINIMAL,
    )


def test_cpython_Test_Csv__test_write_lineterminator():
    for lineterminator in ("\r\n", "\n", "\r", "!@#", "\0"):
        with StringIO() as sio:
            writer = csv.writer(sio, lineterminator=lineterminator)
            writer.writerow(["a", "b"])
            writer.writerow([1, 2])
            writer.writerow(["\r", "\n"])
            assert sio.getvalue() == (
                "a,b"
                + lineterminator
                + "1,2"
                + lineterminator
                + '"\r","\n"'
                + lineterminator
            )


def test_cpython_Test_Csv__test_write_iterable():
    _write_test(iter(["a", 1, "p,q"]), 'a,1,"p,q"')
    _write_test(iter(["a", 1, None]), "a,1,")
    _write_test(iter([]), "")
    _write_test(iter([None]), '""')
    _write_error_test(
        csv.Error,
        iter([None]),
        quoting=csv.QUOTE_NONE,
    )
    _write_test(iter([None, None]), ",")


def test_cpython_Test_Csv__test_writerows():
    class BrokenFile:
        def write(self, buffer):
            raise OSError

    writer = csv.writer(BrokenFile())
    _raises(OSError, writer.writerows, [["a"]])

    with TemporaryFile() as fileobj:
        writer = csv.writer(fileobj)
        _raises(TypeError, writer.writerows, None)
        writer.writerows([["a", "b"], ["c", "d"]])
        fileobj.seek(0)
        assert fileobj.read() == "a,b\r\nc,d\r\n"


def test_cpython_Test_Csv__test_writerows_with_none():
    with TemporaryFile() as fileobj:
        writer = csv.writer(fileobj)
        writer.writerows([["a", None], [None, "d"]])
        fileobj.seek(0)
        assert fileobj.read() == "a,\r\n,d\r\n"

    with TemporaryFile() as fileobj:
        writer = csv.writer(fileobj)
        writer.writerows([[None], ["a"]])
        fileobj.seek(0)
        assert fileobj.read() == '""\r\na\r\n'

    with TemporaryFile() as fileobj:
        writer = csv.writer(fileobj)
        writer.writerows([["a"], [None]])
        fileobj.seek(0)
        assert fileobj.read() == 'a\r\n""\r\n'


def test_cpython_Test_Csv__test_write_empty_fields():
    _write_test((), "")
    _write_test([""], '""')
    _write_error_test(csv.Error, [""], quoting=csv.QUOTE_NONE)
    _write_test([None], '""')
    _write_error_test(csv.Error, [None], quoting=csv.QUOTE_NONE)
    _write_test(["", ""], ",")
    _write_test([None, None], ",")


def test_cpython_Test_Csv__test_write_empty_fields_space_delimiter():
    _write_test(
        [""],
        '""',
        delimiter=" ",
        skipinitialspace=False,
    )
    _write_test(
        [""],
        '""',
        delimiter=" ",
        skipinitialspace=True,
    )
    _write_test(
        [None],
        '""',
        delimiter=" ",
        skipinitialspace=False,
    )
    _write_test(
        [None],
        '""',
        delimiter=" ",
        skipinitialspace=True,
    )

    _write_test(
        ["", ""],
        " ",
        delimiter=" ",
        skipinitialspace=False,
    )
    _write_test(
        ["", ""],
        '"" ""',
        delimiter=" ",
        skipinitialspace=True,
    )
    _write_test(
        [None, None],
        " ",
        delimiter=" ",
        skipinitialspace=False,
    )
    _write_test(
        [None, None],
        '"" ""',
        delimiter=" ",
        skipinitialspace=True,
    )

    _write_test(
        ["", ""],
        " ",
        delimiter=" ",
        skipinitialspace=False,
        quoting=csv.QUOTE_NONE,
    )
    _write_error_test(
        csv.Error,
        ["", ""],
        delimiter=" ",
        skipinitialspace=True,
        quoting=csv.QUOTE_NONE,
    )

    _write_test(
        [None, None],
        " ",
        delimiter=" ",
        skipinitialspace=False,
        quoting=csv.QUOTE_NONE,
    )
    _write_error_test(
        csv.Error,
        [None, None],
        delimiter=" ",
        skipinitialspace=True,
        quoting=csv.QUOTE_NONE,
    )


def test_cpython_Test_Csv__test_writerows_errors():
    class BadIterable:
        def __iter__(self):
            raise OSError

    with TemporaryFile() as fileobj:
        writer = csv.writer(fileobj)
        _raises(TypeError, writer.writerows, None)
        _raises(OSError, writer.writerows, BadIterable())


def test_cpython_Test_Csv__test_read_oddinputs():
    _read_test([], [])
    _read_test([""], [[]])
    _raises(
        csv.Error,
        _read_test,
        ['"ab"c'],
        None,
        strict=1,
    )
    _read_test(['"ab"c'], [["abc"]], doublequote=0)
    _raises(csv.Error, _read_test, [b"abc"], None)


def test_cpython_Test_Csv__test_read_eol():
    _read_test(["a,b", "c,d"], [["a", "b"], ["c", "d"]])
    _read_test(["a,b\n", "c,d\n"], [["a", "b"], ["c", "d"]])
    _read_test(
        ["a,b\r\n", "c,d\r\n"],
        [["a", "b"], ["c", "d"]],
    )
    _read_test(["a,b\r", "c,d\r"], [["a", "b"], ["c", "d"]])

    _raises(csv.Error, next, csv.reader(["a,b\rc,d"]))
    _raises(csv.Error, next, csv.reader(["a,b\nc,d"]))
    _raises(csv.Error, next, csv.reader(["a,b\r\nc,d"]))


def test_cpython_Test_Csv__test_read_eof():
    _read_test(['a,"'], [["a", ""]])
    _read_test(['"a'], [["a"]])
    _read_test(["^"], [["\n"]], escapechar="^")
    _raises(csv.Error, _read_test, ['a,"'], [], strict=True)
    _raises(csv.Error, _read_test, ['"a'], [], strict=True)
    _raises(
        csv.Error,
        _read_test,
        ["^"],
        [],
        escapechar="^",
        strict=True,
    )


def test_cpython_Test_Csv__test_read_nul():
    _read_test(["\0"], [["\0"]])
    _read_test(["a,\0b,c"], [["a", "\0b", "c"]])
    _read_test(["a,b\0,c"], [["a", "b\0", "c"]])
    _read_test(
        ["a,b\\\0,c"],
        [["a", "b\0", "c"]],
        escapechar="\\",
    )
    _read_test(['a,"\0b",c'], [["a", "\0b", "c"]])


def test_cpython_Test_Csv__test_read_delimiter():
    _read_test(["a,b,c"], [["a", "b", "c"]])
    _read_test(["a;b;c"], [["a", "b", "c"]], delimiter=";")
    _read_test(["a\0b\0c"], [["a", "b", "c"]], delimiter="\0")


def test_cpython_Test_Csv__test_read_escape():
    _read_test(["a,\\b,c"], [["a", "b", "c"]], escapechar="\\")
    _read_test(["a,b\\,c"], [["a", "b,c"]], escapechar="\\")
    _read_test(['a,"b\\,c"'], [["a", "b,c"]], escapechar="\\")
    _read_test(['a,"b,\\c"'], [["a", "b,c"]], escapechar="\\")
    _read_test(['a,"b,c\\""'], [["a", 'b,c"']], escapechar="\\")
    _read_test(['a,"b,c"\\'], [["a", "b,c\\"]], escapechar="\\")
    _read_test(["a,^b,c"], [["a", "b", "c"]], escapechar="^")
    _read_test(["a,\0b,c"], [["a", "b", "c"]], escapechar="\0")
    _read_test(["a,\\b,c"], [["a", "\\b", "c"]], escapechar=None)
    _read_test(["a,\\b,c"], [["a", "\\b", "c"]])


def test_cpython_Test_Csv__test_read_quoting():
    _read_test(['1,",3,",5'], [["1", ",3,", "5"]])
    _read_test(
        ['1,",3,",5'],
        [["1", '"', "3", '"', "5"]],
        quotechar=None,
        escapechar="\\",
        quoting=csv.QUOTE_NONE,
    )
    _read_test(
        ['1,",3,",5'],
        [["1", '"', "3", '"', "5"]],
        quoting=csv.QUOTE_NONE,
        escapechar="\\",
    )
    _read_test(
        [',3,"5",7.3, 9'],
        [["", 3, "5", 7.3, 9]],
        quoting=csv.QUOTE_NONNUMERIC,
    )

    _read_test([',,"",'], [["", "", "", ""]])
    _read_test(
        [',,"",'],
        [["", "", "", ""]],
        quoting=csv.QUOTE_NONNUMERIC,
    )

    _read_test(['"a\nb", 7'], [["a\nb", " 7"]])
    _raises(
        ValueError,
        _read_test,
        ["abc,3"],
        [[]],
        quoting=csv.QUOTE_NONNUMERIC,
    )
    _read_test(
        ["1,@,3,@,5"],
        [["1", ",3,", "5"]],
        quotechar="@",
    )
    _read_test(
        ["1,\0,3,\0,5"],
        [["1", ",3,", "5"]],
        quotechar="\0",
    )
    _read_test(
        ["1\\.5,\\.5,.5"],
        [[1.5, 0.5, 0.5]],
        quoting=csv.QUOTE_NONNUMERIC,
        escapechar="\\",
    )


def test_cpython_Test_Csv__test_read_skipinitialspace():
    _read_test(
        ["no space, space,  spaces,\ttab"],
        [["no space", "space", "spaces", "\ttab"]],
        skipinitialspace=True,
    )
    _read_test(
        [" , , "],
        [["", "", ""]],
        skipinitialspace=True,
    )


def test_cpython_Test_Csv__test_read_space_delimiter():
    _read_test(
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
    _read_test(
        ["a   b", "  a  ", "  ", ""],
        [["a", "b"], ["a", ""], [""], []],
        delimiter=" ",
        skipinitialspace=True,
    )


def test_cpython_Test_Csv__test_read_bigfield():
    limit = csv.field_size_limit()
    try:
        size = 257
        bigstring = "X" * size
        bigline = "%s,%s" % (bigstring, bigstring)
        _read_test([bigline], [[bigstring, bigstring]])
        csv.field_size_limit(size)
        _read_test([bigline], [[bigstring, bigstring]])
        assert csv.field_size_limit() == size
        csv.field_size_limit(size - 1)
        _raises(csv.Error, _read_test, [bigline], [])
        _raises(TypeError, csv.field_size_limit, None)
        _raises(TypeError, csv.field_size_limit, 1, None)
    finally:
        csv.field_size_limit(limit)


def test_cpython_Test_Csv__test_read_linenum():
    reader = csv.reader(["line,1", "line,2", "line,3"])
    assert reader.line_num == 0
    next(reader)
    assert reader.line_num == 1
    next(reader)
    assert reader.line_num == 2
    next(reader)
    assert reader.line_num == 3
    _raises(StopIteration, next, reader)
    assert reader.line_num == 3


def test_cpython_Test_Csv__test_roundtrip_quoteed_newlines():
    rows = [
        ["\na", "b\nc", "d\n"],
        ["\re", "f\rg", "h\r"],
        ["\r\ni", "j\r\nk", "l\r\n"],
        ["\n\rm", "n\n\ro", "p\n\r"],
        ["\r\rq", "r\r\rs", "t\r\r"],
        ["\n\nu", "v\n\nw", "x\n\n"],
    ]
    for lineterminator in ("\r\n", "\n", "\r"):
        with TemporaryFile() as fileobj:
            writer = csv.writer(fileobj, lineterminator=lineterminator)
            writer.writerows(rows)
            fileobj.seek(0)
            index = 0
            for row in csv.reader(fileobj):
                assert row == rows[index]
                index += 1


def test_cpython_Test_Csv__test_roundtrip_escaped_unquoted_newlines():
    rows = [
        ["\na", "b\nc", "d\n"],
        ["\re", "f\rg", "h\r"],
        ["\r\ni", "j\r\nk", "l\r\n"],
        ["\n\rm", "n\n\ro", "p\n\r"],
        ["\r\rq", "r\r\rs", "t\r\r"],
        ["\n\nu", "v\n\nw", "x\n\n"],
    ]
    for lineterminator in ("\r\n", "\n", "\r"):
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
                assert row == rows[index]
                index += 1


# TestDialectRegistry -- portable dialect behavior only


def test_cpython_TestDialectRegistry__test_space_dialect():
    class space(csv.excel):
        delimiter = " "
        quoting = csv.QUOTE_NONE
        escapechar = "\\"

    with TemporaryFile() as fileobj:
        fileobj.write("abc   def\nc1ccccc1 benzene\n")
        fileobj.seek(0)
        reader = csv.reader(fileobj, dialect=space())
        assert next(reader) == ["abc", "", "", "def"]
        assert next(reader) == ["c1ccccc1", "benzene"]


def test_cpython_TestDialectRegistry__test_dialect_apply():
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
            assert fileobj.read() == expected

    compare_dialect_123("1,2,3\r\n")
    compare_dialect_123("1,2,3\r\n", dialect=unspecified)
    compare_dialect_123("1\t2\t3\r\n", testA)
    compare_dialect_123("1:2:3\r\n", dialect=testB())
    compare_dialect_123("1;2;3\r\n", dialect=testA, delimiter=";")
    compare_dialect_123("1\u039b2\u039b3\r\n", dialect=testUni)


# TestDialectExcel


def test_cpython_TestDialectExcel__test_single():
    _reader_assert_equal("abc", [["abc"]], "excel")


def test_cpython_TestDialectExcel__test_simple():
    _reader_assert_equal(
        "1,2,3,4,5", [["1", "2", "3", "4", "5"]], "excel"
    )


def test_cpython_TestDialectExcel__test_blankline():
    _reader_assert_equal("", [], "excel")


def test_cpython_TestDialectExcel__test_empty_fields():
    _reader_assert_equal(",", [["", ""]], "excel")


def test_cpython_TestDialectExcel__test_singlequoted():
    _reader_assert_equal('""', [[""]], "excel")


def test_cpython_TestDialectExcel__test_singlequoted_left_empty():
    _reader_assert_equal('"",', [["", ""]], "excel")


def test_cpython_TestDialectExcel__test_singlequoted_right_empty():
    _reader_assert_equal(',""', [["", ""]], "excel")


def test_cpython_TestDialectExcel__test_single_quoted_quote():
    _reader_assert_equal('""""', [['"']], "excel")


def test_cpython_TestDialectExcel__test_quoted_quotes():
    _reader_assert_equal('""""""', [['""']], "excel")


def test_cpython_TestDialectExcel__test_inline_quote():
    _reader_assert_equal('a""b', [['a""b']], "excel")


def test_cpython_TestDialectExcel__test_inline_quotes():
    _reader_assert_equal('a"b"c', [['a"b"c']], "excel")


def test_cpython_TestDialectExcel__test_quotes_and_more():
    _reader_assert_equal('"a"b', [["ab"]], "excel")


def test_cpython_TestDialectExcel__test_lone_quote():
    _reader_assert_equal('a"b', [['a"b']], "excel")


def test_cpython_TestDialectExcel__test_quote_and_quote():
    _reader_assert_equal('"a" "b"', [['a "b"']], "excel")


def test_cpython_TestDialectExcel__test_space_and_quote():
    _reader_assert_equal(' "a"', [[' "a"']], "excel")


def test_cpython_TestDialectExcel__test_quoted():
    _reader_assert_equal(
        '1,2,3,"I think, therefore I am",5,6',
        [["1", "2", "3", "I think, therefore I am", "5", "6"]],
        "excel",
    )


def test_cpython_TestDialectExcel__test_quoted_quote():
    _reader_assert_equal(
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


def test_cpython_TestDialectExcel__test_quoted_nl():
    input_text = (
        '1,2,3,"""I see,""\n'
        'said the blind man","as he picked up his\n'
        'hammer and saw"\n'
        "9,8,7,6"
    )
    _reader_assert_equal(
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


def test_cpython_TestDialectExcel__test_dubious_quote():
    _reader_assert_equal('12,12,1",', [["12", "12", '1"', ""]], "excel")


def test_cpython_TestDialectExcel__test_null():
    _writer_assert_equal([], "", "excel")


def test_cpython_TestDialectExcel__test_single_writer():
    _writer_assert_equal([["abc"]], "abc\r\n", "excel")


def test_cpython_TestDialectExcel__test_simple_writer():
    _writer_assert_equal([[1, 2, "abc", 3, 4]], "1,2,abc,3,4\r\n", "excel")


def test_cpython_TestDialectExcel__test_quotes():
    _writer_assert_equal(
        [[1, 2, 'a"bc"', 3, 4]], '1,2,"a""bc""",3,4\r\n', "excel"
    )


def test_cpython_TestDialectExcel__test_quote_fieldsep():
    _writer_assert_equal([["abc,def"]], '"abc,def"\r\n', "excel")


def test_cpython_TestDialectExcel__test_newlines():
    _writer_assert_equal([[1, 2, "a\nbc", 3, 4]], '1,2,"a\nbc",3,4\r\n', "excel")


class EscapedExcel(csv.excel):
    quoting = csv.QUOTE_NONE
    escapechar = "\\"


# TestEscapedExcel


def test_cpython_TestEscapedExcel__test_escape_fieldsep():
    _writer_assert_equal([["abc,def"]], "abc\\,def\r\n", EscapedExcel())


def test_cpython_TestEscapedExcel__test_read_escape_fieldsep():
    _reader_assert_equal("abc\\,def\r\n", [["abc,def"]], EscapedExcel())


class UnixDialect(csv.excel):
    quotechar = '"'
    doublequote = True
    skipinitialspace = False
    lineterminator = "\n"
    quoting = csv.QUOTE_ALL


# TestDialectUnix -- the unsupported registry name is replaced by a class.


def test_cpython_TestDialectUnix__test_simple_writer():
    _writer_assert_equal(
        [[1, "abc def", "abc"]], '"1","abc def","abc"\n', UnixDialect()
    )


def test_cpython_TestDialectUnix__test_simple_reader():
    _reader_assert_equal(
        '"1","abc def","abc"\n', [["1", "abc def", "abc"]], UnixDialect()
    )


class QuotedEscapedExcel(csv.excel):
    quoting = csv.QUOTE_NONNUMERIC
    escapechar = "\\"


# TestQuotedEscapedExcel


def test_cpython_TestQuotedEscapedExcel__test_write_escape_fieldsep():
    _writer_assert_equal(
        [["abc,def"]], '"abc,def"\r\n', QuotedEscapedExcel()
    )


def test_cpython_TestQuotedEscapedExcel__test_read_escape_fieldsep():
    _reader_assert_equal(
        '"abc\\,def"\r\n', [["abc,def"]], QuotedEscapedExcel()
    )


# TestDictFields


def test_cpython_TestDictFields__test_writeheader_return_value():
    with TemporaryFile("w+", encoding="utf-8", newline="") as fileobj:
        writer = csv.DictWriter(fileobj, fieldnames=["f1", "f2", "f3"])
        writeheader_return_value = writer.writeheader()
        assert writeheader_return_value == 10


def test_cpython_TestDictFields__test_write_simple_dict():
    with TemporaryFile("w+", encoding="utf-8", newline="") as fileobj:
        writer = csv.DictWriter(fileobj, fieldnames=["f1", "f2", "f3"])
        writer.writeheader()
        fileobj.seek(0)
        assert fileobj.readline() == "f1,f2,f3\r\n"
        writer.writerow({"f1": 10, "f3": "abc"})
        fileobj.seek(0)
        fileobj.readline()  # header
        assert fileobj.read() == "10,,abc\r\n"


def test_cpython_TestDictFields__test_write_multiple_dict_rows():
    fileobj = StringIO()
    writer = csv.DictWriter(fileobj, fieldnames=["f1", "f2", "f3"])
    writer.writeheader()
    assert fileobj.getvalue() == "f1,f2,f3\r\n"
    writer.writerows(
        [
            {"f1": 1, "f2": "abc", "f3": "f"},
            {"f1": 2, "f2": 5, "f3": "xyz"},
        ]
    )
    assert fileobj.getvalue() == "f1,f2,f3\r\n1,abc,f\r\n2,5,xyz\r\n"


def test_cpython_TestDictFields__test_write_no_fields():
    fileobj = StringIO()
    _raises(TypeError, csv.DictWriter, fileobj)


def test_cpython_TestDictFields__test_write_fields_not_in_fieldnames():
    with TemporaryFile("w+", encoding="utf-8", newline="") as fileobj:
        writer = csv.DictWriter(fileobj, fieldnames=["f1", "f2", "f3"])
        # Of special note is the non-string key (issue 19449).
        _raises(
            ValueError,
            writer.writerow,
            {"f4": 10, "f2": "spam", 1: "abc"},
        )


def test_cpython_TestDictFields__test_typo_in_extrasaction_raises_error():
    fileobj = StringIO()
    _raises(
        ValueError,
        csv.DictWriter,
        fileobj,
        ["f1", "f2"],
        extrasaction="raised",
    )


def test_cpython_TestDictFields__test_write_field_not_in_field_names_raise():
    fileobj = StringIO()
    writer = csv.DictWriter(fileobj, ["f1", "f2"], extrasaction="raise")
    dictrow = {"f0": 0, "f1": 1, "f2": 2, "f3": 3}
    _raises(ValueError, csv.DictWriter.writerow, writer, dictrow)

    # See bpo-44512 (differently cased "raise" must not mean "ignore").
    writer = csv.DictWriter(fileobj, ["f1", "f2"], extrasaction="RAISE")
    _raises(ValueError, csv.DictWriter.writerow, writer, dictrow)


def test_cpython_TestDictFields__test_write_field_not_in_field_names_ignore():
    fileobj = StringIO()
    writer = csv.DictWriter(fileobj, ["f1", "f2"], extrasaction="ignore")
    dictrow = {"f0": 0, "f1": 1, "f2": 2, "f3": 3}
    csv.DictWriter.writerow(writer, dictrow)
    assert fileobj.getvalue() == "1,2\r\n"

    # bpo-44512
    writer = csv.DictWriter(fileobj, ["f1", "f2"], extrasaction="IGNORE")
    csv.DictWriter.writerow(writer, dictrow)


def test_cpython_TestDictFields__test_dict_reader_fieldnames_accepts_iter():
    fieldnames = ["a", "b", "c"]
    fileobj = StringIO()
    reader = csv.DictReader(fileobj, iter(fieldnames))
    assert reader.fieldnames == fieldnames


def test_cpython_TestDictFields__test_dict_reader_fieldnames_accepts_list():
    fieldnames = ["a", "b", "c"]
    fileobj = StringIO()
    reader = csv.DictReader(fileobj, fieldnames)
    assert reader.fieldnames == fieldnames


def test_cpython_TestDictFields__test_dict_reader_set_fieldnames():
    fieldnames = ["a", "b", "c"]
    fileobj = StringIO()
    reader = csv.DictReader(fileobj)
    assert reader.fieldnames is None
    reader.fieldnames = fieldnames
    assert reader.fieldnames == fieldnames


def test_cpython_TestDictFields__test_dict_writer_fieldnames_rejects_iter():
    fieldnames = ["a", "b", "c"]
    fileobj = StringIO()
    writer = csv.DictWriter(fileobj, iter(fieldnames))
    assert writer.fieldnames == fieldnames


def test_cpython_TestDictFields__test_dict_writer_fieldnames_accepts_list():
    fieldnames = ["a", "b", "c"]
    fileobj = StringIO()
    writer = csv.DictWriter(fileobj, fieldnames)
    assert writer.fieldnames == fieldnames


def test_cpython_TestDictFields__test_dict_reader_fieldnames_is_optional():
    fileobj = StringIO()
    reader = csv.DictReader(fileobj, fieldnames=None)
    assert reader.fieldnames is None


def test_cpython_TestDictFields__test_read_dict_fields():
    with TemporaryFile("w+", encoding="utf-8") as fileobj:
        fileobj.write("1,2,abc\r\n")
        fileobj.seek(0)
        reader = csv.DictReader(fileobj, fieldnames=["f1", "f2", "f3"])
        assert next(reader) == {"f1": "1", "f2": "2", "f3": "abc"}


def test_cpython_TestDictFields__test_read_dict_no_fieldnames():
    with TemporaryFile("w+", encoding="utf-8") as fileobj:
        fileobj.write("f1,f2,f3\r\n1,2,abc\r\n")
        fileobj.seek(0)
        reader = csv.DictReader(fileobj)
        assert next(reader) == {"f1": "1", "f2": "2", "f3": "abc"}
        assert reader.fieldnames == ["f1", "f2", "f3"]


# Two test cases ensure existing ways of implicitly setting fieldnames keep
# working. Both arise from discussion in issue3436.
def test_cpython_TestDictFields__test_read_dict_fieldnames_from_file():
    with TemporaryFile("w+", encoding="utf-8") as fileobj:
        fileobj.write("f1,f2,f3\r\n1,2,abc\r\n")
        fileobj.seek(0)
        reader = csv.DictReader(
            fileobj,
            fieldnames=next(csv.reader(fileobj)),
        )
        assert reader.fieldnames == ["f1", "f2", "f3"]
        assert next(reader) == {"f1": "1", "f2": "2", "f3": "abc"}


def test_cpython_TestDictFields__test_read_dict_fieldnames_chain():
    with TemporaryFile("w+", encoding="utf-8") as fileobj:
        fileobj.write("f1,f2,f3\r\n1,2,abc\r\n")
        fileobj.seek(0)
        reader = csv.DictReader(fileobj)
        first = next(reader)
        assert reader.fieldnames == ["f1", "f2", "f3"]
        assert first == {"f1": "1", "f2": "2", "f3": "abc"}
        for row in reader:
            assert reader.fieldnames == ["f1", "f2", "f3"]
            assert row == {"f1": "1", "f2": "2", "f3": "abc"}


def test_cpython_TestDictFields__test_read_long():
    with TemporaryFile("w+", encoding="utf-8") as fileobj:
        fileobj.write("1,2,abc,4,5,6\r\n")
        fileobj.seek(0)
        reader = csv.DictReader(fileobj, fieldnames=["f1", "f2"])
        assert next(reader) == {
            "f1": "1",
            "f2": "2",
            None: ["abc", "4", "5", "6"],
        }


def test_cpython_TestDictFields__test_read_long_with_rest():
    with TemporaryFile("w+", encoding="utf-8") as fileobj:
        fileobj.write("1,2,abc,4,5,6\r\n")
        fileobj.seek(0)
        reader = csv.DictReader(
            fileobj,
            fieldnames=["f1", "f2"],
            restkey="_rest",
        )
        assert next(reader) == {
            "f1": "1",
            "f2": "2",
            "_rest": ["abc", "4", "5", "6"],
        }


def test_cpython_TestDictFields__test_read_long_with_rest_no_fieldnames():
    with TemporaryFile("w+", encoding="utf-8") as fileobj:
        fileobj.write("f1,f2\r\n1,2,abc,4,5,6\r\n")
        fileobj.seek(0)
        reader = csv.DictReader(fileobj, restkey="_rest")
        assert reader.fieldnames == ["f1", "f2"]
        assert next(reader) == {
            "f1": "1",
            "f2": "2",
            "_rest": ["abc", "4", "5", "6"],
        }


def test_cpython_TestDictFields__test_read_short():
    with TemporaryFile("w+", encoding="utf-8") as fileobj:
        fileobj.write("1,2,abc,4,5,6\r\n1,2,abc\r\n")
        fileobj.seek(0)
        reader = csv.DictReader(
            fileobj,
            fieldnames="1 2 3 4 5 6".split(),
            restval="DEFAULT",
        )
        assert next(reader) == {
            "1": "1",
            "2": "2",
            "3": "abc",
            "4": "4",
            "5": "5",
            "6": "6",
        }
        assert next(reader) == {
            "1": "1",
            "2": "2",
            "3": "abc",
            "4": "DEFAULT",
            "5": "DEFAULT",
            "6": "DEFAULT",
        }


def test_cpython_TestDictFields__test_read_multi():
    sample = [
        "2147483648,43.0e12,17,abc,def\r\n",
        "147483648,43.0e2,17,abc,def\r\n",
        "47483648,43.0,170,abc,def\r\n",
    ]

    reader = csv.DictReader(
        sample,
        fieldnames="i1 float i2 s1 s2".split(),
    )
    assert next(reader) == {
        "i1": "2147483648",
        "float": "43.0e12",
        "i2": "17",
        "s1": "abc",
        "s2": "def",
    }


def test_cpython_TestDictFields__test_read_with_blanks():
    reader = csv.DictReader(
        ["1,2,abc,4,5,6\r\n", "\r\n", "1,2,abc,4,5,6\r\n"],
        fieldnames="1 2 3 4 5 6".split(),
    )
    assert next(reader) == {
        "1": "1",
        "2": "2",
        "3": "abc",
        "4": "4",
        "5": "5",
        "6": "6",
    }
    assert next(reader) == {
        "1": "1",
        "2": "2",
        "3": "abc",
        "4": "4",
        "5": "5",
        "6": "6",
    }


def test_cpython_TestDictFields__test_read_semi_sep():
    reader = csv.DictReader(
        ["1;2;abc;4;5;6\r\n"],
        fieldnames="1 2 3 4 5 6".split(),
        delimiter=";",
    )
    assert next(reader) == {
        "1": "1",
        "2": "2",
        "3": "abc",
        "4": "4",
        "5": "5",
        "6": "6",
    }


# TestDialectValidity


def test_cpython_TestDialectValidity__test_quoting():
    class mydialect(csv.Dialect):
        delimiter = ";"
        escapechar = "\\"
        doublequote = False
        skipinitialspace = True
        lineterminator = "\r\n"
        quoting = csv.QUOTE_NONE

    dialect = csv.reader([], mydialect).dialect
    assert dialect.quoting == csv.QUOTE_NONE

    mydialect.quoting = None
    _raises_any((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)

    mydialect.quoting = 42
    _raises_any((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)

    mydialect.doublequote = True
    mydialect.quoting = csv.QUOTE_ALL
    mydialect.quotechar = '"'
    dialect = csv.reader([], mydialect).dialect
    assert dialect.quoting == csv.QUOTE_ALL
    assert dialect.quotechar == '"'
    assert dialect.doublequote is True

    for quotechar in ("", "''", 4):
        mydialect.quotechar = quotechar
        _raises_any((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)


def test_cpython_TestDialectValidity__test_delimiter():
    class mydialect(csv.Dialect):
        delimiter = ";"
        escapechar = "\\"
        doublequote = False
        skipinitialspace = True
        lineterminator = "\r\n"
        quoting = csv.QUOTE_NONE

    assert csv.reader([], mydialect).dialect.delimiter == ";"
    for delimiter in (":::", "", b",", 4, None):
        mydialect.delimiter = delimiter
        _raises_any((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)


def test_cpython_TestDialectValidity__test_escapechar():
    class mydialect(csv.Dialect):
        delimiter = ";"
        escapechar = "\\"
        doublequote = False
        skipinitialspace = True
        lineterminator = "\r\n"
        quoting = csv.QUOTE_NONE

    assert csv.reader([], mydialect).dialect.escapechar == "\\"
    for escapechar in ("", "**", b"*", 4):
        mydialect.escapechar = escapechar
        _raises_any((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)


def test_cpython_TestDialectValidity__test_lineterminator():
    class mydialect(csv.Dialect):
        delimiter = ";"
        escapechar = "\\"
        doublequote = False
        skipinitialspace = True
        lineterminator = "\r\n"
        quoting = csv.QUOTE_NONE

    assert csv.reader([], mydialect).dialect.lineterminator == "\r\n"
    mydialect.lineterminator = ":::"
    assert csv.reader([], mydialect).dialect.lineterminator == ":::"

    for lineterminator in (4, None):
        mydialect.lineterminator = lineterminator
        _raises_any((csv.Error, TypeError, ValueError), csv.reader, [], mydialect)


def test_cpython_TestDialectValidity__test_invalid_chars():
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
        for value in ("", "abc", b"x", 5, "\n", "\r"):
            _raises_any(
                (csv.Error, TypeError, ValueError),
                create_invalid,
                field_name,
                value,
            )
        if field_name != "delimiter":
            _raises_any(
                (csv.Error, TypeError, ValueError),
                create_invalid,
                field_name,
                " ",
                skipinitialspace=True,
            )


def test_cpython_TestDialectValidity__test_dialect_getattr_non_attribute_error_propagates():
    class BadDialect:
        def __getattr__(self, name):
            raise RuntimeError("boom")

    _raises(RuntimeError, csv.reader, [], BadDialect())
    _raises(RuntimeError, csv.writer, StringIO(), BadDialect())


# TestUnicode


_UNICODE_NAMES = [
    "Martin von L\u00f6wis",
    "Marc Andr\u00e9 Lemburg",
    "Guido van Rossum",
    "Fran\u00e7ois Pinard",
]


def test_cpython_TestUnicode__test_unicode_read():
    with TemporaryFile() as fileobj:
        fileobj.write(",".join(_UNICODE_NAMES) + "\r\n")
        fileobj.seek(0)
        reader = csv.reader(fileobj)
        assert list(reader) == [_UNICODE_NAMES]


def test_cpython_TestUnicode__test_unicode_write():
    with TemporaryFile() as fileobj:
        writer = csv.writer(fileobj)
        writer.writerow(_UNICODE_NAMES)
        expected = ",".join(_UNICODE_NAMES) + "\r\n"
        fileobj.seek(0)
        assert fileobj.read() == expected


# KeyOrderingTest


def test_cpython_KeyOrderingTest__test_ordering_for_the_dict_reader_and_writer():
    count = 0
    for keys in _permutations("abcde"):
        with TemporaryFile() as fileobject:
            writer = csv.DictWriter(fileobject, keys)
            writer.writeheader()
            fileobject.seek(0)
            reader = csv.DictReader(fileobject)
            actual_keys = tuple(reader.fieldnames)
            assert keys == actual_keys
        count += 1
    assert count == 120


def test_cpython_KeyOrderingTest__test_ordered_dict_reader():
    data = [
        "FirstName,LastName",
        "Eric,Idle",
        "Graham,Chapman,Over1,Over2",
        "",
        "Under1",
        "John,Cleese",
    ]

    assert list(csv.DictReader(data)) == [
        {"FirstName": "Eric", "LastName": "Idle"},
        {
            "FirstName": "Graham",
            "LastName": "Chapman",
            None: ["Over1", "Over2"],
        },
        {"FirstName": "Under1", "LastName": None},
        {"FirstName": "John", "LastName": "Cleese"},
    ]

    assert list(csv.DictReader(data, restkey="OtherInfo")) == [
        {"FirstName": "Eric", "LastName": "Idle"},
        {
            "FirstName": "Graham",
            "LastName": "Chapman",
            "OtherInfo": ["Over1", "Over2"],
        },
        {"FirstName": "Under1", "LastName": None},
        {"FirstName": "John", "LastName": "Cleese"},
    ]

    del data[0]
    assert list(csv.DictReader(data, fieldnames=["fname", "lname"])) == [
        {"fname": "Eric", "lname": "Idle"},
        {"fname": "Graham", "lname": "Chapman", None: ["Over1", "Over2"]},
        {"fname": "Under1", "lname": None},
        {"fname": "John", "lname": "Cleese"},
    ]


# MiscTestCase -- the portable Error subclassing check.


def test_cpython_MiscTestCase__test_subclassable():
    class Foo(csv.Error):
        pass

    assert issubclass(Foo, csv.Error)
