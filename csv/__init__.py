"""Small, streaming CSV reader and writer for MicroPython.

The public API is a deliberately limited subset of CPython's ``csv`` module.
The parser follows the same state-machine model while keeping only the current
record in memory.
"""

try:
    from micropython import const
except ImportError:
    def const(value):
        return value


QUOTE_MINIMAL = const(0)
QUOTE_ALL = const(1)
QUOTE_NONNUMERIC = const(2)
QUOTE_NONE = const(3)
QUOTE_STRINGS = const(4)
QUOTE_NOTNULL = const(5)

try:
    _NUMERIC_TYPES = (int, float, complex)
except NameError:
    # Some small MicroPython ports are built without complex-number support.
    _NUMERIC_TYPES = (int, float)

_FIELD_LIMIT = 1024
_CHUNK_SIZE = const(64)

_START_RECORD = const(0)
_START_FIELD = const(1)
_IN_FIELD = const(2)
_IN_QUOTED_FIELD = const(3)
_ESCAPED_CHAR = const(4)
_ESCAPE_IN_QUOTED_FIELD = const(5)
_QUOTE_IN_QUOTED_FIELD = const(6)
_EAT_CRNL = const(7)
_AFTER_ESCAPED_CRNL = const(8)

del const

_DIALECT_ATTRIBUTES = (
    "delimiter",
    "quotechar",
    "escapechar",
    "doublequote",
    "skipinitialspace",
    "lineterminator",
    "quoting",
    "strict",
)

_DEFAULT_DIALECT_VALUES = (
    ",",
    '"',
    None,
    True,
    False,
    "\r\n",
    QUOTE_MINIMAL,
    False,
)


class Error(Exception):
    """Raised when CSV data or configuration is invalid."""


class Dialect:
    """Base class for CSV formatting parameter definitions."""

    _name = ""
    _valid = False
    delimiter = None
    quotechar = None
    escapechar = None
    doublequote = None
    skipinitialspace = None
    lineterminator = None
    quoting = None

    def __init__(self):
        if self.__class__ is not Dialect:
            self._valid = True
        try:
            values = _dialect_values(self)
            _validate_dialect(values)
        except TypeError as exception:
            raise Error(str(exception))


class excel(Dialect):
    """The default comma-separated, CRLF-terminated dialect."""

    delimiter = ","
    quotechar = '"'
    doublequote = True
    skipinitialspace = False
    lineterminator = "\r\n"
    quoting = QUOTE_MINIMAL


class excel_tab(excel):
    """The Excel dialect using a tab delimiter."""

    delimiter = "\t"


class unix_dialect(Dialect):
    """The comma-separated, LF-terminated Unix dialect."""

    delimiter = ","
    quotechar = '"'
    doublequote = True
    skipinitialspace = False
    lineterminator = "\n"
    quoting = QUOTE_ALL


class _Dialect(Dialect):
    def __init__(self, values):
        object.__setattr__(
            self,
            "_values",
            (
                values["delimiter"],
                values["quotechar"],
                values["escapechar"],
                values["doublequote"],
                values["skipinitialspace"],
                values["lineterminator"],
                values["quoting"],
                values["strict"],
            ),
        )

    def __setattr__(self, name, value):
        raise AttributeError("attribute is read-only")

    def __delattr__(self, name):
        raise AttributeError("attribute is read-only")

    @property
    def delimiter(self):
        return self._values[0]

    @property
    def quotechar(self):
        return self._values[1]

    @property
    def escapechar(self):
        return self._values[2]

    @property
    def doublequote(self):
        return self._values[3]

    @property
    def skipinitialspace(self):
        return self._values[4]

    @property
    def lineterminator(self):
        return self._values[5]

    @property
    def quoting(self):
        return self._values[6]

    @property
    def strict(self):
        return self._values[7]


def _one_character(name, value, allow_none):
    if value is None and allow_none:
        return

    if isinstance(value, str):
        if len(value) == 1:
            if value == "\r" or value == "\n":
                raise ValueError("bad " + name + " value")
            return
        actual = "a string of length " + str(len(value))
    else:
        actual = type(value).__name__

    expected = "a unicode character"
    if allow_none:
        expected += " or None"
    raise TypeError(
        '"' + name + '" must be ' + expected + ", not " + actual
    )


def _validate_dialect(values):
    delimiter = values["delimiter"]
    quotechar = values["quotechar"]
    escapechar = values["escapechar"]
    lineterminator = values["lineterminator"]
    quoting = values["quoting"]

    _one_character("delimiter", delimiter, False)
    _one_character("quotechar", quotechar, True)
    _one_character("escapechar", escapechar, True)

    if not isinstance(lineterminator, str):
        raise TypeError(
            '"lineterminator" must be a string, not '
            + type(lineterminator).__name__
        )
    if type(quoting) is not int or quoting not in (
        QUOTE_MINIMAL,
        QUOTE_ALL,
        QUOTE_NONNUMERIC,
        QUOTE_NONE,
        QUOTE_STRINGS,
        QUOTE_NOTNULL,
    ):
        raise TypeError('bad "quoting" value')
    if quotechar is None and quoting != QUOTE_NONE:
        raise TypeError("quotechar must be set if quoting is enabled")
    if values["skipinitialspace"]:
        if quotechar == " " or escapechar == " ":
            raise ValueError("space quotechar or escapechar is ambiguous")

    characters = [delimiter]
    if quotechar is not None:
        characters.append(quotechar)
    if escapechar is not None:
        characters.append(escapechar)

    index = 0
    while index < len(characters):
        character = characters[index]
        if character in lineterminator:
            raise ValueError("dialect character occurs in lineterminator")
        later = index + 1
        while later < len(characters):
            if character == characters[later]:
                raise ValueError("dialect characters must be different")
            later += 1
        index += 1

    values["doublequote"] = bool(values["doublequote"])
    values["skipinitialspace"] = bool(values["skipinitialspace"])
    values["strict"] = bool(values["strict"])


def _dialect_values(source):
    values = {}
    index = 0
    while index < len(_DIALECT_ATTRIBUTES):
        name = _DIALECT_ATTRIBUTES[index]
        values[name] = getattr(source, name, _DEFAULT_DIALECT_VALUES[index])
        index += 1
    return values


_DIALECTS = {}
_DIALECT_NOT_GIVEN = object()


def get_dialect(name):
    """Return the immutable dialect snapshot registered under *name*."""

    try:
        return _DIALECTS[name]
    except KeyError:
        raise Error("unknown dialect")


def list_dialects():
    """Return a new list containing all registered dialect names."""

    return list(_DIALECTS.keys())


def unregister_dialect(name):
    """Remove a named dialect from the process-local registry."""

    try:
        del _DIALECTS[name]
    except KeyError:
        raise Error("unknown dialect")
    return None


def register_dialect(name, dialect=_DIALECT_NOT_GIVEN, **fmtparams):
    """Validate and register an immutable snapshot of a dialect."""

    if not isinstance(name, str):
        raise TypeError("dialect name must be a string")

    snapshot = _resolve_dialect_for_use(dialect, fmtparams)
    _DIALECTS[name] = snapshot
    return None


def _resolve_dialect(dialect, fmtparams):
    return _resolve_dialect_for_use(dialect, fmtparams)


def _resolve_dialect_for_use(dialect, fmtparams):
    if dialect is _DIALECT_NOT_GIVEN or dialect is None:
        source = _CANONICAL_EXCEL_DIALECT
        source_has_quoting = False
        if not fmtparams:
            return source
    elif isinstance(dialect, str):
        source = get_dialect(dialect)
        source_has_quoting = True
        if not fmtparams:
            return source
    else:
        source = dialect
        if isinstance(source, _Dialect) and not fmtparams:
            return source
        source_has_quoting = (
            getattr(source, "quoting", _DIALECT_NOT_GIVEN)
            is not _DIALECT_NOT_GIVEN
        )

    values = _dialect_values(source)

    for name in fmtparams:
        if name not in _DIALECT_ATTRIBUTES:
            raise TypeError(name + " is an invalid keyword argument")
        values[name] = fmtparams[name]

    if (
        values["quotechar"] is None
        and "quoting" not in fmtparams
        and not source_has_quoting
    ):
        values["quoting"] = QUOTE_NONE

    _validate_dialect(values)
    return _Dialect(values)


_CANONICAL_EXCEL_DIALECT = _resolve_dialect_for_use(excel, {})

register_dialect("excel", _CANONICAL_EXCEL_DIALECT)
register_dialect("excel-tab", excel_tab)
register_dialect("unix", unix_dialect)


def field_size_limit(*args):
    """Get or set the maximum decoded field length in characters."""

    global _FIELD_LIMIT

    if len(args) == 0:
        return _FIELD_LIMIT
    if len(args) != 1:
        raise TypeError("field_size_limit expected at most one argument")

    new_limit = args[0]
    if type(new_limit) is not int:
        raise TypeError("field limit must be an integer")
    if new_limit < 0:
        raise ValueError("field limit must be nonnegative")

    old_limit = _FIELD_LIMIT
    _FIELD_LIMIT = new_limit
    return old_limit


class _Reader:
    def __init__(self, csvfile, dialect):
        self._input = iter(csvfile)
        self.dialect = dialect
        self.line_num = 0
        self._exhausted = False
        self._reading = False
        self._field_parts = []
        self._field_chars = []
        self._field_length = 0

    def __iter__(self):
        return self

    def _reset_field(self):
        del self._field_parts[:]
        del self._field_chars[:]
        self._field_length = 0

    def _append_char(self, character):
        if self._field_length >= _FIELD_LIMIT:
            raise Error("field larger than field limit")

        self._field_chars.append(character)
        self._field_length += 1
        if len(self._field_chars) == _CHUNK_SIZE:
            self._field_parts.append("".join(self._field_chars))
            del self._field_chars[:]

    def _save_field(self, row, unquoted):
        if self._field_chars:
            self._field_parts.append("".join(self._field_chars))
            del self._field_chars[:]

        if len(self._field_parts) == 0:
            value = ""
        elif len(self._field_parts) == 1:
            value = self._field_parts[0]
        else:
            value = "".join(self._field_parts)

        del self._field_parts[:]
        self._field_length = 0

        if unquoted:
            if self.dialect.quoting == QUOTE_STRINGS:
                if value:
                    value = float(value)
                else:
                    value = None
            elif self.dialect.quoting == QUOTE_NOTNULL:
                if not value:
                    value = None
            elif self.dialect.quoting == QUOTE_NONNUMERIC and value:
                value = float(value)
        row.append(value)

    def __next__(self):
        if self._reading:
            raise Error("iterator has already advanced the reader")

        self._reading = True
        try:
            if self._exhausted:
                raise StopIteration

            row = []
            state = _START_RECORD
            unquoted = False
            saw_line = False
            self._reset_field()

            while True:
                try:
                    line = next(self._input)
                except StopIteration:
                    self._exhausted = True
                    if not saw_line:
                        raise StopIteration
                    if self.dialect.strict:
                        raise Error("unexpected end of data")
                    self._save_field(row, unquoted)
                    return row

                saw_line = True
                self.line_num += 1
                if not isinstance(line, str):
                    raise Error("iterator should return strings")

                position = 0
                line_length = len(line)
                while position <= line_length:
                    if position == line_length:
                        character = None
                    else:
                        character = line[position]

                    if state == _START_RECORD:
                        if character is None:
                            return row
                        if character == "\r" or character == "\n":
                            state = _EAT_CRNL
                        else:
                            state = _START_FIELD
                            continue

                    elif state == _START_FIELD:
                        unquoted = True
                        if character is None:
                            self._save_field(row, unquoted)
                            return row
                        if character == "\r" or character == "\n":
                            self._save_field(row, unquoted)
                            state = _EAT_CRNL
                        elif (
                            character == self.dialect.quotechar
                            and self.dialect.quoting != QUOTE_NONE
                        ):
                            unquoted = False
                            state = _IN_QUOTED_FIELD
                        elif character == self.dialect.escapechar:
                            state = _ESCAPED_CHAR
                        elif character == " " and self.dialect.skipinitialspace:
                            pass
                        elif character == self.dialect.delimiter:
                            self._save_field(row, unquoted)
                        else:
                            self._append_char(character)
                            state = _IN_FIELD

                    elif state == _IN_FIELD:
                        if character is None:
                            self._save_field(row, unquoted)
                            return row
                        if character == "\r" or character == "\n":
                            self._save_field(row, unquoted)
                            state = _EAT_CRNL
                        elif character == self.dialect.escapechar:
                            state = _ESCAPED_CHAR
                        elif character == self.dialect.delimiter:
                            self._save_field(row, unquoted)
                            state = _START_FIELD
                        else:
                            self._append_char(character)

                    elif state == _ESCAPED_CHAR:
                        if character is None:
                            self._append_char("\n")
                            state = _IN_FIELD
                        elif character == "\r" or character == "\n":
                            self._append_char(character)
                            state = _AFTER_ESCAPED_CRNL
                        else:
                            self._append_char(character)
                            state = _IN_FIELD

                    elif state == _AFTER_ESCAPED_CRNL:
                        if character is None:
                            pass
                        elif character == "\r" or character == "\n":
                            self._save_field(row, unquoted)
                            state = _EAT_CRNL
                        elif character == self.dialect.escapechar:
                            state = _ESCAPED_CHAR
                        elif character == self.dialect.delimiter:
                            self._save_field(row, unquoted)
                            state = _START_FIELD
                        else:
                            # Keep this state across a synthetic line boundary.
                            # The escaped newline makes the following physical
                            # line part of the same logical record.
                            self._append_char(character)

                    elif state == _IN_QUOTED_FIELD:
                        if character is None:
                            pass
                        elif character == self.dialect.escapechar:
                            state = _ESCAPE_IN_QUOTED_FIELD
                        elif character == self.dialect.quotechar:
                            if self.dialect.doublequote:
                                state = _QUOTE_IN_QUOTED_FIELD
                            else:
                                state = _IN_FIELD
                        else:
                            self._append_char(character)

                    elif state == _ESCAPE_IN_QUOTED_FIELD:
                        if character is None:
                            self._append_char("\n")
                        else:
                            self._append_char(character)
                        state = _IN_QUOTED_FIELD

                    elif state == _QUOTE_IN_QUOTED_FIELD:
                        if character == self.dialect.quotechar:
                            self._append_char(character)
                            state = _IN_QUOTED_FIELD
                        elif character == self.dialect.delimiter:
                            self._save_field(row, unquoted)
                            state = _START_FIELD
                        elif character is None:
                            self._save_field(row, unquoted)
                            return row
                        elif character == "\r" or character == "\n":
                            self._save_field(row, unquoted)
                            state = _EAT_CRNL
                        elif self.dialect.strict:
                            raise Error("delimiter expected after quotechar")
                        else:
                            self._append_char(character)
                            state = _IN_FIELD

                    elif state == _EAT_CRNL:
                        if character == "\r" or character == "\n":
                            pass
                        elif character is None:
                            return row
                        else:
                            raise Error(
                                "new-line character seen in unquoted field - "
                                "do you need to open the file with newline=''?"
                            )

                    position += 1
        finally:
            self._reading = False


class _Writer:
    def __init__(self, csvfile, dialect):
        write = getattr(csvfile, "write", None)
        if not callable(write):
            raise TypeError("argument must have a write method")

        self._write = write
        self.dialect = dialect
        self._output_chars = []
        self._write_total = 0
        self._write_result_known = True

    def _flush(self):
        if not self._output_chars:
            return

        text = "".join(self._output_chars)
        del self._output_chars[:]
        result = self._write(text)
        if isinstance(result, int):
            self._write_total += result
        else:
            self._write_result_known = False

    def _emit_char(self, character):
        self._output_chars.append(character)
        if len(self._output_chars) == _CHUNK_SIZE:
            self._flush()

    def _emit_text(self, text):
        for character in text:
            self._emit_char(character)

    def _field_details(self, value, only_field):
        if value is None:
            text = ""
        elif isinstance(value, str):
            text = value
        else:
            text = str(value)

        if self.dialect.quoting == QUOTE_ALL:
            quoted = True
        elif self.dialect.quoting == QUOTE_NONNUMERIC:
            quoted = not isinstance(value, _NUMERIC_TYPES)
        elif self.dialect.quoting == QUOTE_STRINGS:
            quoted = isinstance(value, str)
        elif self.dialect.quoting == QUOTE_NOTNULL:
            quoted = value is not None
        else:
            quoted = False

        if only_field and text == "":
            if self.dialect.quoting == QUOTE_NONE:
                raise Error("single empty field record must be quoted")
            quoted = True

        if (
            text == ""
            and self.dialect.delimiter == " "
            and self.dialect.skipinitialspace
        ):
            if self.dialect.quoting == QUOTE_NONE or (
                value is None
                and self.dialect.quoting in (QUOTE_STRINGS, QUOTE_NOTNULL)
            ):
                raise Error("empty field must be quoted")
            quoted = True

        for character in text:
            if character == self.dialect.escapechar:
                continue

            if character == self.dialect.quotechar:
                if self.dialect.quoting == QUOTE_NONE or not self.dialect.doublequote:
                    if self.dialect.escapechar is None:
                        raise Error("need to escape, but no escapechar set")
                else:
                    quoted = True
            elif (
                character == self.dialect.delimiter
                or character == "\r"
                or character == "\n"
                or character in self.dialect.lineterminator
            ):
                if self.dialect.quoting == QUOTE_NONE:
                    if self.dialect.escapechar is None:
                        raise Error("need to escape, but no escapechar set")
                else:
                    quoted = True

        return text, quoted

    def _write_field(self, text, quoted):
        if quoted:
            self._emit_char(self.dialect.quotechar)

        for character in text:
            if character == self.dialect.escapechar:
                self._emit_char(self.dialect.escapechar)
                self._emit_char(character)
            elif character == self.dialect.quotechar:
                if self.dialect.quoting == QUOTE_NONE or not self.dialect.doublequote:
                    self._emit_char(self.dialect.escapechar)
                    self._emit_char(character)
                else:
                    self._emit_char(character)
                    self._emit_char(character)
            elif (
                not quoted
                and self.dialect.quoting == QUOTE_NONE
                and (
                    character == self.dialect.delimiter
                    or character == "\r"
                    or character == "\n"
                    or character in self.dialect.lineterminator
                )
            ):
                self._emit_char(self.dialect.escapechar)
                self._emit_char(character)
            else:
                self._emit_char(character)

        if quoted:
            self._emit_char(self.dialect.quotechar)

    def _write_value(self, value, first, only_field):
        text, quoted = self._field_details(value, only_field)
        if not first:
            self._emit_char(self.dialect.delimiter)
        self._write_field(text, quoted)

    def _write_prepared(self, text, quoted, first):
        if not first:
            self._emit_char(self.dialect.delimiter)
        self._write_field(text, quoted)

    def writerow(self, row):
        del self._output_chars[:]
        self._write_total = 0
        self._write_result_known = True

        try:
            try:
                row_iterator = iter(row)
            except TypeError:
                raise Error("iterable expected")
            try:
                first_value = next(row_iterator)
            except StopIteration:
                self._emit_text(self.dialect.lineterminator)
                self._flush()
                if self._write_result_known:
                    return self._write_total
                return None

            first_is_none = first_value is None
            first_text, first_quoted = self._field_details(first_value, False)
            del first_value

            if first_text:
                # Emit a nonempty first field before asking a one-pass row
                # producer for its next potentially large value.
                self._write_prepared(first_text, first_quoted, True)
                del first_text
                for value in row_iterator:
                    self._write_value(value, False, False)
                    del value
            else:
                # Only a sole empty field needs one-item lookahead so it can
                # be distinguished from an empty record when read back.
                try:
                    second_value = next(row_iterator)
                except StopIteration:
                    if self.dialect.quoting == QUOTE_NONE or (
                        first_is_none
                        and self.dialect.quoting in (QUOTE_STRINGS, QUOTE_NOTNULL)
                    ):
                        raise Error("single empty field record must be quoted")
                    self._write_prepared(first_text, True, True)
                    del first_text
                else:
                    self._write_prepared(first_text, first_quoted, True)
                    del first_text
                    self._write_value(second_value, False, False)
                    del second_value
                    for value in row_iterator:
                        self._write_value(value, False, False)
                        del value

            self._emit_text(self.dialect.lineterminator)
            self._flush()
        except:
            del self._output_chars[:]
            raise

        if self._write_result_known:
            return self._write_total
        return None

    def writerows(self, rows):
        for row in rows:
            self.writerow(row)
        return None


def reader(csvfile, dialect=_DIALECT_NOT_GIVEN, **fmtparams):
    """Return a streaming iterator over CSV records."""

    return _Reader(csvfile, _resolve_dialect(dialect, fmtparams))


def writer(csvfile, dialect=_DIALECT_NOT_GIVEN, **fmtparams):
    """Return a streaming CSV writer for a text sink."""

    return _Writer(csvfile, _resolve_dialect(dialect, fmtparams))


def _retain_fieldnames(fieldnames):
    if fieldnames is not None:
        field_iterator = iter(fieldnames)
        if field_iterator is fieldnames:
            return list(field_iterator)
    return fieldnames


class DictReader:
    """Read CSV records lazily as dictionaries."""

    def __init__(
        self,
        csvfile,
        fieldnames=None,
        restkey=None,
        restval=None,
        dialect="excel",
        **fmtparams
    ):
        self._fieldnames = _retain_fieldnames(fieldnames)
        self.restkey = restkey
        self.restval = restval
        self.reader = reader(csvfile, dialect, **fmtparams)
        self.line_num = 0

    def __iter__(self):
        return self

    @property
    def dialect(self):
        return self.reader.dialect

    @property
    def fieldnames(self):
        if self._fieldnames is None:
            try:
                self._fieldnames = next(self.reader)
            except StopIteration:
                pass
        self.line_num = self.reader.line_num
        return self._fieldnames

    @fieldnames.setter
    def fieldnames(self, value):
        self._fieldnames = value

    def __next__(self):
        if self.line_num == 0:
            # Accessing the property consumes an inferred header, if needed.
            self.fieldnames

        while True:
            row = next(self.reader)
            self.line_num = self.reader.line_num
            if row != []:
                break

        fieldnames = self.fieldnames
        result = {}
        field_count = len(fieldnames)
        row_count = len(row)

        common_count = field_count
        if row_count < common_count:
            common_count = row_count

        index = 0
        while index < common_count:
            result[fieldnames[index]] = row[index]
            index += 1

        if row_count > field_count:
            # Reuse the parsed row list for the extra values instead of
            # allocating a second list with row[field_count:].
            del row[:field_count]
            result[self.restkey] = row
        else:
            while index < field_count:
                result[fieldnames[index]] = self.restval
                index += 1

        return result


class DictWriter:
    """Write dictionary rows lazily in a fixed field order."""

    def __init__(
        self,
        csvfile,
        fieldnames,
        restval="",
        extrasaction="raise",
        dialect="excel",
        **fmtparams
    ):
        self.fieldnames = _retain_fieldnames(fieldnames)
        self.restval = restval

        extrasaction = extrasaction.lower()
        if extrasaction != "raise" and extrasaction != "ignore":
            raise ValueError("extrasaction must be 'raise' or 'ignore'")
        self.extrasaction = extrasaction
        self.writer = writer(csvfile, dialect, **fmtparams)

    @property
    def dialect(self):
        return self.writer.dialect

    def writeheader(self):
        # The fieldnames are already in output order; avoid constructing a
        # temporary dictionary solely to turn it back into a sequence.
        return self.writer.writerow(self.fieldnames)

    def _dict_values(self, rowdict):
        if self.extrasaction == "raise":
            wrong_fields = None
            for key in rowdict.keys():
                if key not in self.fieldnames:
                    if wrong_fields is None:
                        wrong_fields = []
                    wrong_fields.append(repr(key))
            if wrong_fields is not None:
                raise ValueError(
                    "dict contains fields not in fieldnames: "
                    + ", ".join(wrong_fields)
                )

        for key in self.fieldnames:
            yield rowdict.get(key, self.restval)

    def writerow(self, rowdict):
        return self.writer.writerow(self._dict_values(rowdict))

    def writerows(self, rowdicts):
        for rowdict in rowdicts:
            self.writerow(rowdict)
            del rowdict
        return None


_SNIFFER_CHARACTER_LIMIT = 1024
_SNIFFER_LINE_LIMIT = 64
_SNIFFER_HEADER_ROWS = 21


def _sniffer_end(data):
    """Return the end of the bounded prefix inspected by ``Sniffer``."""

    end = len(data)
    if end > _SNIFFER_CHARACTER_LIMIT:
        end = _SNIFFER_CHARACTER_LIMIT

    position = 0
    lines = 0
    while position < end:
        character = data[position]
        if character == "\n":
            lines += 1
        elif character == "\r":
            if position + 1 >= end or data[position + 1] != "\n":
                lines += 1

        position += 1
        if lines == _SNIFFER_LINE_LIMIT:
            return position

    return end


def _next_physical_line(data, end, start):
    """Return ``(content_end, next_start)`` for one bounded line."""

    position = start
    while position < end:
        character = data[position]
        if character == "\n":
            return position, position + 1
        if character == "\r":
            next_start = position + 1
            if next_start < end and data[next_start] == "\n":
                next_start += 1
            return position, next_start
        position += 1
    return end, end


class _SnifferLines:
    """Yield one bounded physical line at a time without retaining them."""

    def __init__(self, data, end):
        self._data = data
        self._end = end
        self._position = 0

    def __iter__(self):
        return self

    def __next__(self):
        if self._position >= self._end:
            raise StopIteration

        start = self._position
        content_end, self._position = _next_physical_line(
            self._data, self._end, start
        )
        # Include the physical line ending, as a normal text-file iterator
        # does.  Only this one line is allocated at a time.
        if self._position > content_end:
            return self._data[start:self._position]
        return self._data[start:content_end]


def _sniffer_nonempty_lines(data, end):
    count = 0
    start = 0
    while start < end:
        content_end, next_start = _next_physical_line(data, end, start)
        if content_end != start:
            count += 1
        start = next_start
    return count


def _sniffer_delimiter_mode(data, end, delimiter, row_limit):
    """Return CPython's ``(frequency, adjusted rows)`` mode pair."""

    counts = []
    start = 0
    while start < end and len(counts) < row_limit:
        content_end, next_start = _next_physical_line(data, end, start)
        if content_end != start:
            frequency = 0
            position = start
            while position < content_end:
                if data[position] == delimiter:
                    frequency += 1
                position += 1
            counts.append(frequency)
        start = next_start

    if not counts:
        return 0, 0

    mode = counts[0]
    mode_rows = 0
    index = 0
    while index < len(counts):
        candidate = counts[index]
        candidate_rows = 0
        other = 0
        while other < len(counts):
            if counts[other] == candidate:
                candidate_rows += 1
            other += 1
        if candidate_rows > mode_rows:
            mode = candidate
            mode_rows = candidate_rows
        index += 1

    # Subtract all rows belonging to other frequency buckets.  A tied mode
    # therefore has an adjusted score of zero regardless of insertion order.
    return mode, mode_rows - (len(counts) - mode_rows)


def _sniffer_candidates(delimiters):
    if delimiters is None:
        value = 0
        while value < 127:
            character = chr(value)
            if character != "\r" and character != "\n":
                yield character
            value += 1
        return

    index = 0
    while index < len(delimiters):
        character = delimiters[index]
        if character != "\r" and character != "\n":
            previous = 0
            while previous < index and delimiters[previous] != character:
                previous += 1
            if previous == index:
                yield character
        index += 1


def _sniffer_skipinitialspace(data, end, delimiter):
    start = 0
    while start < end:
        content_end, next_start = _next_physical_line(data, end, start)
        if content_end != start:
            delimiters = 0
            followed_by_space = 0
            position = start
            while position < content_end:
                if data[position] == delimiter:
                    delimiters += 1
                    if (
                        position + 1 < content_end
                        and data[position + 1] == " "
                    ):
                        followed_by_space += 1
                position += 1
            return delimiters == followed_by_space
        start = next_start
    return False


def _sniffer_is_word(character):
    value = ord(character)
    return (
        character == "_"
        or 48 <= value <= 57
        or 65 <= value <= 90
        or 97 <= value <= 122
        # Small MicroPython ports do not provide ``str.isalnum`` or Unicode
        # categories.  Treat non-ASCII text conservatively as word content;
        # an explicitly supplied non-ASCII delimiter is still found by the
        # frequency pass.
        or value >= 128
    )


def _sniffer_is_quote_delimiter(character, delimiters=None):
    explicitly_allowed = (
        delimiters is not None and character in delimiters
    )
    return (
        character != "\r"
        and character != "\n"
        and character != "'"
        and character != '"'
        and (explicitly_allowed or not _sniffer_is_word(character))
    )


def _sniffer_line_start(data, position):
    return (
        position == 0
        or data[position - 1] == "\n"
        or data[position - 1] == "\r"
    )


def _sniffer_line_end(data, end, position):
    return (
        position >= end
        or data[position] == "\n"
        or data[position] == "\r"
    )


def _sniffer_left_delimiter(data, position, delimiters=None):
    if _sniffer_line_start(data, position):
        return None, False

    previous = data[position - 1]
    if previous == " " and position >= 2:
        before_space = data[position - 2]
        if _sniffer_is_quote_delimiter(before_space, delimiters):
            return before_space, True
    if _sniffer_is_quote_delimiter(previous, delimiters):
        return previous, False
    return None, False


def _sniffer_add_vote(characters, counts, spaces, character, has_space):
    index = 0
    while index < len(characters):
        if characters[index] == character:
            counts[index] += 1
            if has_space:
                spaces[index] += 1
            return
        index += 1

    characters.append(character)
    counts.append(1)
    if has_space:
        spaces.append(1)
    else:
        spaces.append(0)


def _sniffer_quote_family(data, end, family, delimiters):
    """Manually evaluate one of CPython's four quote regex shapes."""

    quotechars = []
    quote_counts = []
    delimiter_chars = []
    delimiter_counts = []
    delimiter_spaces = []
    position = 0
    search_start = 0

    while position < end:
        quotechar = data[position]
        if quotechar != "'" and quotechar != '"':
            position += 1
            continue

        left, left_space = _sniffer_left_delimiter(
            data, position, delimiters
        )
        if family == 1 or family == 3:
            if left is None:
                position += 1
                continue
            left_position = position - 1
            if left_space:
                left_position -= 1
            # ``findall`` resumes after the complete previous match.  Its
            # trailing delimiter therefore cannot also start the next match.
            if left_position < search_start:
                position += 1
                continue
        elif not _sniffer_line_start(data, position):
            position += 1
            continue

        closing = position + 1
        right = None
        while closing < end:
            if data[closing] == quotechar:
                after = closing + 1
                if family == 1:
                    if after < end and data[after] == left:
                        right = left
                        break
                elif family == 2:
                    if (
                        after < end
                        and _sniffer_is_quote_delimiter(
                            data[after], delimiters
                        )
                    ):
                        right = data[after]
                        break
                elif _sniffer_line_end(data, end, after):
                    break
            closing += 1

        if closing >= end:
            position += 1
            continue

        quote_index = 0
        while (
            quote_index < len(quotechars)
            and quotechars[quote_index] != quotechar
        ):
            quote_index += 1
        if quote_index == len(quotechars):
            quotechars.append(quotechar)
            quote_counts.append(1)
        else:
            quote_counts[quote_index] += 1

        delimiter = None
        has_space = False
        if family == 1 or family == 3:
            delimiter = left
            has_space = left_space
        elif family == 2:
            delimiter = right
            if closing + 2 < end and data[closing + 2] == " ":
                has_space = True

        if delimiter is not None and (
            delimiters is None or delimiter in delimiters
        ):
            _sniffer_add_vote(
                delimiter_chars,
                delimiter_counts,
                delimiter_spaces,
                delimiter,
                has_space,
            )

        position = closing + 1
        if family == 1 or family == 2:
            position += 1
        search_start = position

    return (
        quotechars,
        quote_counts,
        delimiter_chars,
        delimiter_counts,
        delimiter_spaces,
    )


def _sniffer_doublequote(data, end, delimiter, quotechar):
    """Detect a doubled quote inside a delimiter-bounded quoted field."""

    position = 0
    while position < end:
        if data[position] != quotechar:
            position += 1
            continue

        at_start = _sniffer_line_start(data, position)
        if not at_start and delimiter:
            previous = data[position - 1]
            at_start = previous == delimiter
            if (
                not at_start
                and previous == " "
                and position >= 2
                and data[position - 2] == delimiter
            ):
                at_start = True
        if not at_start:
            position += 1
            continue

        closing = position + 1
        while closing < end:
            if data[closing] == quotechar:
                after = closing + 1
                if _sniffer_line_end(data, end, after) or (
                    delimiter and after < end and data[after] == delimiter
                ):
                    break
            closing += 1

        if closing >= end:
            position += 1
            continue

        inside = position + 1
        while inside + 1 < closing:
            if data[inside] == quotechar and data[inside + 1] == quotechar:
                return True
            inside += 1
        position = closing + 1

    return False


def _sniffer_float(value):
    try:
        float(value)
        return True
    except (ValueError, OverflowError, TypeError):
        return False


def _sniffer_number(value):
    if _sniffer_float(value):
        return True

    # Prefer the runtime's own complex parser when that optional type exists.
    try:
        complex(value)
        return True
    except (ValueError, OverflowError, TypeError, NameError):
        pass

    # Small ports may omit ``complex``.  Recognize its common textual forms
    # so header inference remains portable (notably ``j`` and ``1+1j``).
    text = value.strip()
    if len(text) >= 2 and text[0] == "(" and text[-1] == ")":
        text = text[1:-1].strip()
    if not text or (text[-1] != "j" and text[-1] != "J"):
        return False

    body = text[:-1]
    if body == "" or body == "+" or body == "-":
        return True

    split = -1
    position = 1
    while position < len(body):
        character = body[position]
        if character == "+" or character == "-":
            if body[position - 1] != "e" and body[position - 1] != "E":
                split = position
        position += 1

    if split < 0:
        return _sniffer_float(body)

    real = body[:split]
    imaginary = body[split:]
    if imaginary == "+" or imaginary == "-":
        imaginary_valid = True
    else:
        imaginary_valid = _sniffer_float(imaginary)
    return _sniffer_float(real) and imaginary_valid


class Sniffer:
    """Infer a dialect and probable header from a bounded text sample."""

    def __init__(self):
        self.preferred = [",", "\t", ";", " ", ":"]

    def sniff(self, sample, delimiters=None):
        """Return a dialect inferred from the bounded prefix of *sample*."""

        if not isinstance(sample, str):
            raise TypeError("sample must be a string")
        if delimiters is not None and not isinstance(delimiters, str):
            raise TypeError("delimiters must be a string or None")

        quotechar, doublequote, delimiter, skipinitialspace = (
            self._guess_quote_and_delimiter(sample, delimiters)
        )
        if not delimiter:
            delimiter, skipinitialspace = self._guess_delimiter(
                sample, delimiters
            )
        if not delimiter:
            raise Error("Could not determine delimiter")

        class dialect(Dialect):
            _name = "sniffed"
            lineterminator = "\r\n"
            quoting = QUOTE_MINIMAL

        dialect.doublequote = doublequote
        dialect.delimiter = delimiter
        dialect.quotechar = quotechar or '"'
        dialect.skipinitialspace = skipinitialspace
        return dialect

    def _guess_quote_and_delimiter(self, data, delimiters):
        if not isinstance(data, str):
            raise TypeError("sample must be a string")
        if delimiters is not None and not isinstance(delimiters, str):
            raise TypeError("delimiters must be a string or None")

        end = _sniffer_end(data)
        family = 1
        result = None
        while family <= 4:
            result = _sniffer_quote_family(data, end, family, delimiters)
            if result[0]:
                break
            family += 1

        if not result or not result[0]:
            return "", False, None, False

        quotechars, quote_counts, chars, counts, spaces = result
        quote_index = 0
        index = 1
        while index < len(quotechars):
            if quote_counts[index] > quote_counts[quote_index]:
                quote_index = index
            index += 1
        quotechar = quotechars[quote_index]

        if chars:
            delimiter_index = 0
            index = 1
            while index < len(chars):
                if counts[index] > counts[delimiter_index]:
                    delimiter_index = index
                index += 1
            delimiter = chars[delimiter_index]
            skipinitialspace = (
                counts[delimiter_index] == spaces[delimiter_index]
            )
        else:
            delimiter = ""
            skipinitialspace = False

        doublequote = _sniffer_doublequote(
            data, end, delimiter, quotechar
        )
        return quotechar, doublequote, delimiter, skipinitialspace

    def _guess_delimiter(self, data, delimiters):
        if not isinstance(data, str):
            raise TypeError("sample must be a string")
        if delimiters is not None and not isinstance(delimiters, str):
            raise TypeError("delimiters must be a string or None")

        end = _sniffer_end(data)
        rows = _sniffer_nonempty_lines(data, end)
        if rows == 0:
            return "", False

        chunk = rows
        if chunk > 10:
            chunk = 10
        checkpoint = chunk
        while checkpoint <= rows:
            best_adjusted = 0
            for candidate in _sniffer_candidates(delimiters):
                expected, adjusted = _sniffer_delimiter_mode(
                    data, end, candidate, checkpoint
                )
                if expected > 0 and adjusted > best_adjusted:
                    best_adjusted = adjusted

            threshold = 100
            while (
                threshold >= 90
                and best_adjusted * 100 < threshold * checkpoint
            ):
                threshold -= 1

            if threshold >= 90 and best_adjusted > 0:
                qualified = 0
                sole = ""
                preferred = ""
                preferred_rank = len(self.preferred)
                dominant = ""
                dominant_expected = -1
                dominant_adjusted = -1

                for candidate in _sniffer_candidates(delimiters):
                    expected, adjusted = _sniffer_delimiter_mode(
                        data, end, candidate, checkpoint
                    )
                    if (
                        expected <= 0
                        or adjusted <= 0
                        or adjusted * 100 < threshold * checkpoint
                    ):
                        continue

                    qualified += 1
                    sole = candidate
                    rank = 0
                    while (
                        rank < len(self.preferred)
                        and self.preferred[rank] != candidate
                    ):
                        rank += 1
                    if rank < preferred_rank:
                        preferred = candidate
                        preferred_rank = rank

                    if (
                        expected > dominant_expected
                        or (
                            expected == dominant_expected
                            and adjusted > dominant_adjusted
                        )
                        or (
                            expected == dominant_expected
                            and adjusted == dominant_adjusted
                            and (not dominant or candidate > dominant)
                        )
                    ):
                        dominant = candidate
                        dominant_expected = expected
                        dominant_adjusted = adjusted

                if qualified == 1:
                    delimiter = sole
                elif preferred:
                    delimiter = preferred
                else:
                    delimiter = dominant
                return delimiter, _sniffer_skipinitialspace(
                    data, end, delimiter
                )

            if checkpoint == rows:
                break
            checkpoint += chunk
            if checkpoint > rows:
                checkpoint = rows

        return "", False

    def has_header(self, sample):
        """Return whether the bounded sample probably begins with a header."""

        if not isinstance(sample, str):
            raise TypeError("sample must be a string")

        end = _sniffer_end(sample)
        csv_reader = reader(
            _SnifferLines(sample, end), self.sniff(sample)
        )
        header = next(csv_reader)
        columns = len(header)

        # None is unclassified, -1 is numeric, -2 is discarded, and other
        # nonnegative integers are consistent string lengths.
        column_types = [None] * columns
        checked = 0
        while checked < _SNIFFER_HEADER_ROWS:
            try:
                row = next(csv_reader)
            except StopIteration:
                break
            checked += 1
            if len(row) != columns:
                continue

            column = 0
            while column < columns:
                old_type = column_types[column]
                if old_type != -2:
                    if _sniffer_number(row[column]):
                        new_type = -1
                    else:
                        new_type = len(row[column])

                    if old_type is None:
                        column_types[column] = new_type
                    elif old_type != new_type:
                        column_types[column] = -2
                column += 1

        votes = 0
        column = 0
        while column < columns:
            column_type = column_types[column]
            if column_type == -2:
                column += 1
                continue
            if column_type is None:
                # CPython's attempted ``None(header[column])`` raises and
                # therefore contributes a header vote when there are no rows.
                votes += 1
            elif column_type >= 0:
                if len(header[column]) != column_type:
                    votes += 1
                else:
                    votes -= 1
            elif _sniffer_number(header[column]):
                votes -= 1
            else:
                votes += 1
            column += 1

        return votes > 0
