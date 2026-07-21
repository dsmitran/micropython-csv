"""Optional bounded CSV dialect and header inference."""

from . import Dialect, Error, QUOTE_MINIMAL, reader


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
        try:
            dialect.__module__ = "csv"
        except (AttributeError, TypeError):
            pass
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


try:
    Sniffer.__module__ = "csv"
except (AttributeError, TypeError):
    pass
