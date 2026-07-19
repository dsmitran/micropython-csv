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


def test_reader_rejects_non_text_input():
    _raises(csv.Error, lambda: list(csv.reader([b"a,b\r\n"])))
    _raises(csv.Error, lambda: list(csv.reader(["a,b\r\n", 3])))
    _raises(csv.Error, lambda: list(csv.reader(["a,b\nc,d\n"])))
    _raises(TypeError, lambda: csv.reader(123))


def test_field_size_limit_default_boundaries_and_validation():
    original = csv.field_size_limit()
    assert original == 1024
    try:
        boundary = "x" * original
        assert _read([boundary]) == [[boundary]]
        _raises(csv.Error, lambda: _read([boundary + "x"]))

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
