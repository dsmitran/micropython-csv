"""Behavior tests for the small, pure-MicroPython csv package.

The project test runner deliberately has no dependency on unittest or pytest,
so each test below is a plain function using assertions.
"""

import csv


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

    def __init__(self):
        self.calls = []

    def write(self, text):
        assert isinstance(text, str)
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


class _WriteFailure(Exception):
    pass


class _FailingSink:
    def write(self, text):
        raise _WriteFailure("write failed")


class _Rows:
    """One-pass row iterator used to reject sequence-only implementations."""

    def __init__(self, sink):
        self._index = 0
        self.consumed = 0
        self._sink = sink

    def __iter__(self):
        return self

    def __next__(self):
        rows = (("a", 1), ("b", 2))
        if self._index == 1:
            assert self._sink.value() == "a,1\r\n"
        elif self._index == 2:
            assert self._sink.value() == "a,1\r\nb,2\r\n"
        if self._index >= len(rows):
            raise StopIteration
        row = rows[self._index]
        self._index += 1
        self.consumed += 1
        return row


class _DictRows:
    """One-pass dictionaries proving DictWriter.writerows stays lazy."""

    def __init__(self, sink):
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
            assert self._sink.value() == "Ada,1\r\n"
        elif self._index == 2:
            assert self._sink.value() == "Ada,1\r\nBob,2\r\n"
        if self._index >= len(rows):
            raise StopIteration
        row = rows[self._index]
        self._index += 1
        self.consumed += 1
        return row


class _Fields:
    """One-pass row proving that a large first field is emitted eagerly."""

    def __init__(self, sink):
        self._sink = sink
        self._index = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._index == 0:
            self._index = 1
            return "x" * 65
        if self._index == 1:
            assert self._sink.value() == "x" * 64
            self._index = 2
            return "end"
        raise StopIteration


def _raises(exception_type, function):
    try:
        function()
    except exception_type:
        return
    raise AssertionError("expected an exception")


def _raises_configuration_error(function):
    """Allow CPython's TypeError or this package's documented csv.Error."""

    try:
        function()
    except (csv.Error, TypeError, ValueError):
        return
    raise AssertionError("expected a configuration error")


def _read(lines, dialect="excel", **fmtparams):
    return list(csv.reader(lines, dialect, **fmtparams))


def _write_row(row, dialect="excel", **fmtparams):
    sink = _RecordingSink()
    result = csv.writer(sink, dialect, **fmtparams).writerow(row)
    return sink.value(), result, sink.calls


def _physical_lines(text):
    """Split text into physical lines while retaining each terminator."""

    lines = []
    start = 0
    index = 0
    while index < len(text):
        char = text[index]
        if char == "\r":
            index += 1
            if index < len(text) and text[index] == "\n":
                index += 1
            lines.append(text[start:index])
            start = index
        elif char == "\n":
            index += 1
            lines.append(text[start:index])
            start = index
        else:
            index += 1
    if start < len(text):
        lines.append(text[start:])
    return lines


def test_constants_and_builtin_dialects():
    assert csv.QUOTE_MINIMAL == 0
    assert csv.QUOTE_ALL == 1
    assert csv.QUOTE_NONNUMERIC == 2
    assert csv.QUOTE_NONE == 3

    assert isinstance(csv.excel(), csv.Dialect)
    assert isinstance(csv.excel_tab(), csv.Dialect)
    assert csv.excel.delimiter == ","
    assert csv.excel.quotechar == '"'
    assert csv.excel.doublequote is True
    assert csv.excel.skipinitialspace is False
    assert csv.excel.lineterminator == "\r\n"
    assert csv.excel.quoting == csv.QUOTE_MINIMAL
    assert csv.excel_tab.delimiter == "\t"


def test_reader_rfc4180_records_and_quotes():
    rows = _read(
        [
            "name,age,city\r\n",
            'Alice,30,"New York, NY"\r\n',
            'Bob,25,"He said ""hello"""\r\n',
        ]
    )
    assert rows == [
        ["name", "age", "city"],
        ["Alice", "30", "New York, NY"],
        ["Bob", "25", 'He said "hello"'],
    ]


def test_reader_multiline_fields_and_newline_styles():
    rows = _read(
        [
            '1,"first line\r\n',
            'second line",3\r\n',
            "4,uses-lf,6\n",
            "7,uses-cr,9\r",
            "10,no-final-newline,12",
        ]
    )
    assert rows == [
        ["1", "first line\r\nsecond line", "3"],
        ["4", "uses-lf", "6"],
        ["7", "uses-cr", "9"],
        ["10", "no-final-newline", "12"],
    ]


def test_reader_empty_records_and_fields():
    rows = _read(["\r\n", ",\r\n", "a,\r\n", ',"",b\r\n'])
    assert rows == [[], ["", ""], ["a", ""], ["", "", "b"]]


def test_reader_spaces_and_mixed_row_widths():
    data = ["a, b,  c\r\n", "one,two\r\n", "only-one\r\n"]
    assert _read(data) == [
        ["a", " b", "  c"],
        ["one", "two"],
        ["only-one"],
    ]
    assert _read(data, skipinitialspace=True) == [
        ["a", "b", "c"],
        ["one", "two"],
        ["only-one"],
    ]


def test_reader_quote_nonnumeric_and_quote_none():
    rows = _read(
        ['1,2.5,"3",,"hello"\r\n'], quoting=csv.QUOTE_NONNUMERIC
    )
    assert rows == [[1.0, 2.5, "3", "", "hello"]]
    _raises(
        ValueError,
        lambda: _read(["1,not-a-number\r\n"], quoting=csv.QUOTE_NONNUMERIC),
    )
    assert _read(['"a",b\r\n'], quoting=csv.QUOTE_NONE) == [['"a"', "b"]]


def test_dialect_names_classes_instances_and_overrides():
    class PipeDialect(csv.excel):
        delimiter = "|"
        lineterminator = "\n"
        skipinitialspace = True

    named = csv.reader(["a\tb\r\n"], "excel-tab")
    assert named.dialect.delimiter == "\t"
    assert list(named) == [["a", "b"]]

    from_class = csv.reader(["a| b\n"], PipeDialect)
    assert from_class.dialect.delimiter == "|"
    assert from_class.dialect.skipinitialspace is True
    assert list(from_class) == [["a", "b"]]

    from_instance = csv.reader(["a|b\n"], PipeDialect())
    assert list(from_instance) == [["a", "b"]]

    sink = _RecordingSink()
    configured_writer = csv.writer(sink, PipeDialect, delimiter=";")
    assert configured_writer.dialect.delimiter == ";"
    assert configured_writer.dialect.lineterminator == "\n"
    configured_writer.writerow(["a", "b"])
    assert sink.value() == "a;b\n"


def test_reader_is_lazy_and_reports_physical_line_number():
    source = _LineSource(
        ["a,b\r\n", '"long\r\n', 'field",c\r\n', "d,e"]
    )
    parsed = csv.reader(source)
    assert parsed.line_num == 0

    assert next(parsed) == ["a", "b"]
    assert source.consumed == 1
    assert parsed.line_num == 1

    assert next(parsed) == ["long\r\nfield", "c"]
    assert source.consumed == 3
    assert parsed.line_num == 3

    assert next(parsed) == ["d", "e"]
    assert source.consumed == 4
    assert parsed.line_num == 4
    _raises(StopIteration, lambda: next(parsed))


def test_reader_permissive_and_strict_malformed_input():
    assert _read(['"unterminated']) == [["unterminated"]]
    _raises(csv.Error, lambda: _read(['"unterminated'], strict=True))

    assert _read(['"a"x,b\r\n']) == [["ax", "b"]]
    _raises(csv.Error, lambda: _read(['"a"x,b\r\n'], strict=True))

    assert _read(["abc\\"], escapechar="\\") == [["abc\n"]]
    _raises(
        csv.Error,
        lambda: _read(["abc\\"], escapechar="\\", strict=True),
    )

    continued = ["\\\n", "continued"]
    assert _read(continued, escapechar="\\") == [["\ncontinued"]]
    _raises(
        csv.Error,
        lambda: _read(continued, escapechar="\\", strict=True),
    )


def test_reader_rejects_non_text_input():
    _raises(csv.Error, lambda: list(csv.reader([b"a,b\r\n"])))
    _raises(csv.Error, lambda: list(csv.reader(["a,b\r\n", 3])))
    _raises(csv.Error, lambda: list(csv.reader(["a,b\nc,d\n"])))
    _raises(TypeError, lambda: csv.reader(123))


def test_invalid_dialect_configuration():
    _raises_configuration_error(lambda: csv.reader([], delimiter=""))
    _raises_configuration_error(lambda: csv.reader([], delimiter="::"))
    _raises_configuration_error(lambda: csv.reader([], quotechar=""))
    _raises_configuration_error(lambda: csv.reader([], escapechar="xx"))
    _raises_configuration_error(lambda: csv.reader([], quoting=99))
    _raises_configuration_error(
        lambda: csv.reader([], quotechar=None, quoting=csv.QUOTE_MINIMAL)
    )
    _raises_configuration_error(lambda: csv.reader([], quotechar=None))
    _raises(csv.Error, lambda: csv.reader([], "does-not-exist"))


def test_field_size_limit_default_boundaries_and_validation():
    original = csv.field_size_limit()
    assert original == 1024
    try:
        previous = csv.field_size_limit(8)
        assert previous == original
        assert csv.field_size_limit() == 8
        assert _read(["12345678\r\n"]) == [["12345678"]]
        _raises(csv.Error, lambda: _read(["123456789\r\n"]))
        _raises(
            csv.Error,
            lambda: _read(["123456789\r\n"], strict=True),
        )
        _raises_configuration_error(lambda: csv.field_size_limit(-1))
        _raises_configuration_error(lambda: csv.field_size_limit(1.5))
    finally:
        csv.field_size_limit(original)


def test_writer_minimal_quoting_and_value_conversion():
    output, result, calls = _write_row(
        [None, 12, 3.5, "plain", "has,comma", 'has"quote', "line\nbreak"]
    )
    expected = ',12,3.5,plain,"has,comma","has""quote","line\nbreak"\r\n'
    assert output == expected
    assert result == len(expected)
    assert len(calls) >= 1


def test_writer_quote_modes():
    output, result, calls = _write_row(
        ["a", "b,c", 'd"e', ""], quoting=csv.QUOTE_ALL
    )
    assert output == '"a","b,c","d""e",""\r\n'
    assert result == len(output)

    output, result, calls = _write_row(
        [1, 2.5, "3", "hello", None], quoting=csv.QUOTE_NONNUMERIC
    )
    assert output == '1,2.5,"3","hello",""\r\n'
    assert result == len(output)

    output, result, calls = _write_row(
        ["a,b", 'c"d', "x\\y"],
        quoting=csv.QUOTE_NONE,
        escapechar="\\",
    )
    assert output == 'a\\,b,c\\"d,x\\\\y\r\n'
    assert result == len(output)

    _raises(
        csv.Error,
        lambda: _write_row(["a,b"], quoting=csv.QUOTE_NONE),
    )
    _raises(
        csv.Error,
        lambda: _write_row(
            [""], quoting=csv.QUOTE_NONE, escapechar="\\"
        ),
    )

    output, result, calls = _write_row(["x\\y"], escapechar="\\")
    assert output == "x\\\\y\r\n"
    assert result == len(output)

    try:
        complex_value = complex(1, 2)
    except NameError:
        complex_value = None
    if complex_value is not None:
        output, result, calls = _write_row(
            [complex_value], quoting=csv.QUOTE_NONNUMERIC
        )
        assert output == str(complex_value) + "\r\n"
        assert result == len(output)


def test_writer_custom_format_and_round_trip():
    row = ["alpha", "semi;colon", "single'quote", "line\nbreak", ""]
    output, result, calls = _write_row(
        row,
        delimiter=";",
        quotechar="'",
        escapechar="\\",
        doublequote=False,
        lineterminator="\n",
    )
    assert output == "alpha;'semi;colon';single\\'quote;'line\nbreak';\n"
    assert result == len(output)
    assert _read(
        _physical_lines(output),
        delimiter=";",
        quotechar="'",
        escapechar="\\",
        doublequote=False,
    ) == [row]


def test_writer_distinguishes_empty_row_and_single_empty_field():
    empty_row, empty_result, calls = _write_row([])
    empty_field, field_result, calls = _write_row([""])
    assert empty_row == "\r\n"
    assert empty_field == '""\r\n'
    assert empty_result == len(empty_row)
    assert field_result == len(empty_field)
    assert _read([empty_row, empty_field]) == [[], [""]]


def test_writer_streams_large_rows_in_small_chunks():
    field = "x" * 193
    sink = _RecordingSink()
    result = csv.writer(sink).writerow([field])
    expected = field + "\r\n"

    assert sink.value() == expected
    assert result == len(expected)
    assert len(sink.calls) > 1
    for call in sink.calls:
        assert len(call) <= 64
        assert len(call) < len(expected)

    sink = _RecordingSink()
    result = csv.writer(sink).writerow(_Fields(sink))
    expected = ("x" * 65) + ",end\r\n"
    assert sink.value() == expected
    assert result == len(expected)
    for call in sink.calls:
        assert len(call) <= 64

    terminator = "X" * 70
    sink = _RecordingSink()
    result = csv.writer(sink, lineterminator=terminator).writerow(["aXb"])
    expected = '"aXb"' + terminator
    assert sink.value() == expected
    assert result == len(expected)
    assert len(sink.calls) > 1
    for call in sink.calls:
        assert len(call) <= 64


def test_writerows_accepts_one_pass_iterators():
    sink = _RecordingSink()
    rows = _Rows(sink)
    result = csv.writer(sink).writerows(rows)
    assert result is None
    assert rows.consumed == 2
    assert sink.value() == "a,1\r\nb,2\r\n"


def test_writer_return_values_and_write_errors():
    sink = _NoneSink()
    result = csv.writer(sink).writerow(["a", "b"])
    assert result is None
    assert "".join(sink.calls) == "a,b\r\n"

    sink = _MixedReturnSink()
    field = "x" * 130
    result = csv.writer(sink).writerow([field])
    assert result is None
    assert sink.value() == field + "\r\n"
    assert len(sink.calls) > 2

    _raises(
        _WriteFailure,
        lambda: csv.writer(_FailingSink()).writerow(["a", "b"]),
    )


def test_read_write_round_trip():
    original = [
        ["name", "note", "value"],
        ["alpha", "comma, quote \" and newline\ninside", "10"],
        ["", "", "tail"],
    ]
    sink = _RecordingSink()
    writer = csv.writer(sink)
    assert writer.writerows(original) is None
    assert _read(_physical_lines(sink.value())) == original


def test_dict_reader_infers_header_lazily_and_tracks_line_num():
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

    assert source.consumed == 0
    assert rows.line_num == 0
    assert rows.fieldnames == ["name", "note"]
    assert source.consumed == 1
    assert rows.line_num == 1

    assert next(rows) == {"name": "Ada", "note": "first\r\nsecond"}
    assert source.consumed == 3
    assert rows.line_num == 3

    # DictReader skips blank records but still counts their physical lines.
    assert next(rows) == {"name": "Bob", "note": "plain"}
    assert source.consumed == 5
    assert rows.line_num == 5
    _raises(StopIteration, lambda: next(rows))


def test_dict_reader_explicit_fields_rest_values_and_blank_rows():
    source = _LineSource(["\r\n", "Ada,42,admin\r\n", "Bob\r\n"])
    rows = csv.DictReader(
        source,
        fieldnames=("name", "age"),
        restkey="remaining",
        restval="unknown",
    )

    # Explicit field names mean the first nonblank record is data.
    assert source.consumed == 0
    assert next(rows) == {
        "name": "Ada",
        "age": "42",
        "remaining": ["admin"],
    }
    assert source.consumed == 2
    assert rows.line_num == 2

    assert next(rows) == {"name": "Bob", "age": "unknown"}
    assert source.consumed == 3
    assert rows.line_num == 3


def test_dict_reader_fieldname_iterator_and_format_parameters():
    source = _LineSource(["Ada;42\n", "Bob;37\n"])
    fieldnames = iter(("name", "age"))
    rows = csv.DictReader(source, fieldnames, delimiter=";")

    assert list(rows) == [
        {"name": "Ada", "age": "42"},
        {"name": "Bob", "age": "37"},
    ]
    # One-pass field names must be retained for every result row.
    assert rows.fieldnames == ["name", "age"]
    assert source.consumed == 2
    assert rows.line_num == 2
    assert rows.dialect.delimiter == ";"

    empty = csv.DictReader([])
    assert empty.fieldnames is None
    _raises(StopIteration, lambda: next(empty))

    assert list(csv.DictReader(["name\r\n", '""\r\n'])) == [
        {"name": ""}
    ]
    assert list(csv.DictReader(["a,b\r\n", "1,2,3\r\n"])) == [
        {"a": "1", "b": "2", None: ["3"]}
    ]
    assert list(csv.DictReader(["a,a\r\n", "1,2\r\n"])) == [
        {"a": "2"}
    ]


def test_dict_writer_header_rows_order_and_restval():
    sink = _RecordingSink()
    rows = csv.DictWriter(
        sink,
        fieldnames=("name", "age", "city"),
        restval="unknown",
    )

    result = rows.writeheader()
    assert result == len("name,age,city\r\n")
    assert sink.value() == "name,age,city\r\n"
    assert rows.dialect.delimiter == ","

    result = rows.writerow({"city": "London", "name": "Ada"})
    assert result == len("Ada,unknown,London\r\n")
    assert sink.value() == "name,age,city\r\nAda,unknown,London\r\n"

    # A one-pass fieldname iterator is materialized once and remains reusable.
    sink = _RecordingSink()
    rows = csv.DictWriter(sink, iter(("left", "right")))
    rows.writeheader()
    rows.writerow({"right": "R", "left": "L"})
    assert sink.value() == "left,right\r\nL,R\r\n"


def test_dict_writer_extra_fields_raise_or_ignore():
    sink = _RecordingSink()
    rows = csv.DictWriter(sink, ("name",), extrasaction="raise")
    _raises(ValueError, lambda: rows.writerow({"name": "Ada", "age": 42}))
    assert sink.value() == ""

    sink = _RecordingSink()
    rows = csv.DictWriter(sink, ("name",), extrasaction="IGNORE")
    result = rows.writerow({"name": "Ada", "age": 42})
    assert sink.value() == "Ada\r\n"
    assert result == len(sink.value())

    _raises(
        ValueError,
        lambda: csv.DictWriter(_RecordingSink(), ("name",), extrasaction="drop"),
    )


def test_dict_writer_writerows_is_lazy():
    sink = _RecordingSink()
    dictionaries = _DictRows(sink)
    rows = csv.DictWriter(sink, ("name", "value"))

    assert rows.writerows(dictionaries) is None
    assert dictionaries.consumed == 2
    assert sink.value() == "Ada,1\r\nBob,2\r\n"

    sink = _RecordingSink()
    rows = csv.DictWriter(sink, ("data",))
    field = "x" * 193
    result = rows.writerow({"data": field})
    assert sink.value() == field + "\r\n"
    assert result == len(sink.value())
    for call in sink.calls:
        assert len(call) <= 64


def test_dict_writer_propagates_write_results_and_errors():
    sink = _NoneSink()
    rows = csv.DictWriter(sink, ("name", "value"))
    assert rows.writeheader() is None
    assert rows.writerow({"name": "Ada", "value": 1}) is None
    assert "".join(sink.calls) == "name,value\r\nAda,1\r\n"

    _raises(
        _WriteFailure,
        lambda: csv.DictWriter(_FailingSink(), ("name",)).writerow(
            {"name": "Ada"}
        ),
    )
