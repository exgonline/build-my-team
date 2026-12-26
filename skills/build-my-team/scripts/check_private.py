#!/usr/bin/env python3
"""Look for private details in files before anybody else sees them.

    python3 check_private.py letter.docx newsletter/       these files, and the team's own notes

It stands in the folder of a team. "private_files" in the team.json beside it says which files are private. Names, addresses, phone
numbers and other entries from those files are looked for in the files you name. Nothing leaves this computer and nothing is changed.
What it finds is shown half hidden. Exit code: 0 nothing found, 1 something found, 2 it could not look properly.

A private file is best as a list: a spreadsheet, or a text with one entry on each line. Pictures and PDF files cannot be read.
It finds copies, not meaning: "one family can't pay" gives a person away and passes this check. So a person still reads the text.
Python 3.9 or newer, standard library only.
"""
from __future__ import annotations

import csv
import html
import io
import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path
from typing import Iterator, NamedTuple
from xml.etree import ElementTree

TEXT_FILES = {".txt", ".md", ".csv", ".tsv", ".json", ".html", ".htm", ".eml", ".rtf", ".xml", ".yaml", ".yml", ".ics", ".vcf", ""}
OFFICE_FILES = {".docx": r"word/.*\.xml", ".pptx": r"ppt/(slides|notesSlides)/.*\.xml", ".odt": r"content\.xml", ".ods": r"content\.xml"}
MAX_BYTES = 20_000_000
MIN_LETTERS = 4
MIN_DIGITS = 7
PHONE_END = 9  # +44 7700 900123 and 07700 900123 end in the same nine digits
CARD_DIGITS = 13
SHORT_LINE = 6  # words. A text with only lines this short is a list, one entry on each line
SAME_KIND = 3  # a column with this many rows for each different entry holds kinds, such as "adult" and "child", and no persons
MAX_WORDS = 8  # a longer cell is a remark, not an entry

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
NUMBER = re.compile(r"\+?\(?\d(?:[ ()./-]{0,3}\d){6,}")
WORD = re.compile(r"\w+")


class Unreadable(Exception):
    pass


class Find(NamedTuple):
    place: str
    line: int
    hidden: str
    source: str
    """The private file it also stands in, or an empty text when it only looks private"""


def sheet_rows(path: Path) -> list[list[str]]:
    """The rows of every sheet of an Excel file."""
    space = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

    def tree(archive: zipfile.ZipFile, name: str) -> ElementTree.Element:
        if archive.getinfo(name).file_size > MAX_BYTES:
            raise Unreadable("it is too large")
        data = archive.read(name)
        if b"<!DOCTYPE" in data:
            raise Unreadable("it is not an ordinary Excel file")
        return ElementTree.fromstring(data)

    def text(element: ElementTree.Element) -> str:
        return "".join(part.text or "" for part in element.iter(f"{space}t"))

    rows = []
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            shared = [text(item) for item in tree(archive, "xl/sharedStrings.xml").iter(f"{space}si")] if "xl/sharedStrings.xml" in names else []
            for name in sorted(name for name in names if re.fullmatch(r"xl/worksheets/[^/]+\.xml", name)):
                for row in tree(archive, name).iter(f"{space}row"):
                    cells = {}
                    for place, cell in enumerate(row.iter(f"{space}c")):
                        value = cell.findtext(f"{space}v") or ""
                        column = re.sub(r"\d", "", cell.get("r", "")) or str(place)
                        cells[column] = shared[int(value)] if cell.get("t") == "s" and value else value or text(cell)
                    rows.append(cells)
    except (zipfile.BadZipFile, ElementTree.ParseError, OSError, RuntimeError, NotImplementedError, ValueError, LookupError) as error:
        raise Unreadable(f"it cannot be read as an Excel file ({error})") from error
    columns = sorted({column for row in rows for column in row}, key=lambda column: (len(column), column))
    return [[row.get(column, "") for column in columns] for row in rows]


def office_text(path: Path) -> str:
    wanted = re.compile(OFFICE_FILES[path.suffix.lower()])
    parts = []
    try:
        with zipfile.ZipFile(path) as archive:
            for info in archive.infolist():
                if wanted.fullmatch(info.filename):
                    if info.file_size > MAX_BYTES:
                        raise Unreadable("it is too large")
                    parts.append(archive.read(info).decode("utf-8", errors="replace"))
    except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError) as error:
        raise Unreadable(str(error)) from error
    # The end of a paragraph, a cell or a line starts a new line. Everything else in <> goes, also inside a word
    text = re.sub(r"</(?:w:p|a:p|text:p|text:h|si|c|row)>|<(?:w:br|w:tab|text:line-break)\b[^>]*>", "\n", "\n".join(parts))
    return html.unescape(re.sub(r"<[^>]*>", "", text))


def read(path: Path) -> str:
    kind = path.suffix.lower()
    if kind == ".xlsx":
        return "\n".join("\t".join(row) for row in sheet_rows(path))
    if kind in OFFICE_FILES:
        return office_text(path)
    if kind not in TEXT_FILES:
        raise Unreadable(f"{kind} files cannot be read here")
    try:
        if path.stat().st_size > MAX_BYTES:
            raise Unreadable("it is too large")
        data = path.read_bytes()
    except OSError as error:
        raise Unreadable(error.strerror or "it cannot be opened") from error
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def files_in(path: Path) -> Iterator[Path]:
    if path.is_dir():
        yield from sorted(item for item in path.rglob("*") if item.is_file() and not item.name.startswith("."))
    else:
        yield path


def words(text: str) -> tuple[str, ...]:
    return tuple(WORD.findall(unicodedata.normalize("NFKC", text).casefold()))


def digits(text: str) -> str:
    return "".join(re.findall(r"\d", text))[-PHONE_END:]


def table(path: Path) -> list[list[str]] | None:
    """The rows of a list, or None for running text."""
    kind = path.suffix.lower()
    if kind == ".xlsx":
        return sheet_rows(path)
    text = read(path)
    if kind in (".csv", ".tsv"):
        mark = "\t" if kind == ".tsv" else max("\t;,", key=text[:4000].count)
        return list(csv.reader(io.StringIO(text), delimiter=mark))
    lines = [line.strip(" \t-*") for line in text.splitlines() if line.strip()]
    if lines and all(len(words(line)) <= SHORT_LINE for line in lines):
        return [[line] for line in lines]
    return None


def entries(rows: list[list[str]]) -> Iterator[str]:
    """Every cell that can be a person, an address or a number, without the headings and the columns of kinds."""
    head, body = (rows[0], rows[1:]) if len(rows) > 1 and len(rows[0]) > 1 else ([], rows)
    for column in range(max(map(len, body), default=0)):
        cells = [row[column].strip() for row in body if column < len(row) and row[column].strip()]
        # A family shares its surname, so a column of names always counts
        heading = head[column].casefold() if column < len(head) else ""
        if not heading.strip().endswith(("name", "names")) and len(cells) >= SAME_KIND * len({words(cell) for cell in cells}):
            continue
        for cell in cells:
            if len(words(cell)) > MAX_WORDS:
                continue
            yield cell
            parts = [part.strip() for part in re.split(r"[,;\n]", cell) if part.strip()]
            if len(parts) > 1:
                # "12 High Street, Leeds" gives the street. "Okafor, Margaret" is also "Margaret Okafor"
                yield from (part for part in parts if len(words(part)) > 1)
                if len(parts) == 2:
                    yield f"{parts[1]} {parts[0]}"


class Private(NamedTuple):
    by_first_word: dict[str, dict[tuple[str, ...], tuple[str, str]]]
    numbers: dict[str, tuple[str, str]]


def collect(paths: list[Path], root: Path) -> tuple[Private, list[str], list[str]]:
    """The private entries, what could not be read, and what was read only in part."""
    found, problems, notes = Private({}, {}), [], []
    for path in paths:
        try:
            rows = table(path)
            text = read(path)
        except (Unreadable, csv.Error) as error:
            problems.append(f"{shown(path, root)}: {error}")
            continue
        if rows is None:
            notes.append(f"{shown(path, root)} is running text: only its email addresses and long numbers are compared, no names")
        for cell in [*(entries(rows) if rows else []), *EMAIL.findall(text), *NUMBER.findall(text)]:
            key, number = words(cell), digits(cell)
            if NUMBER.fullmatch(cell) and len(number) >= MIN_DIGITS:
                found.numbers.setdefault(number, (cell, shown(path, root)))
            elif key and len(re.sub(r"[\W\d_]", "", cell)) >= MIN_LETTERS:
                found.by_first_word.setdefault(key[0], {}).setdefault(key, (cell, shown(path, root)))
    return found, problems, notes


def shown(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return str(path)


def looks_private(number: str) -> bool:
    """A phone number or a card, and not a date with a time."""
    length = len(re.sub(r"\D", "", number))
    return length >= CARD_DIGITS or (length >= PHONE_END and number.lstrip("(")[0] in "+0")


def hide(text: str) -> str:
    """Enough to find it in the file, and too little to give it away here."""
    if NUMBER.fullmatch(text.strip()):
        return f"a number that ends in {digits(text)[-2:]}"
    return re.sub(r"\w+", lambda word: word[0][0] + "***", text)


def look(text: str, place: str, private: Private) -> list[Find]:
    text = unicodedata.normalize("NFKC", text)
    finds, taken = [], set()

    def add(start: int, value: str, source: str) -> None:
        line = text.count("\n", 0, start) + 1
        if (line, value.casefold()) not in taken:
            taken.add((line, value.casefold()))
            finds.append(Find(place, line, hide(value), source))

    spots = [(match.group().casefold(), match.start(), match.group()) for match in WORD.finditer(text)]
    for index, (word, start, as_written) in enumerate(spots):
        for key, (cell, source) in private.by_first_word.get(word, {}).items():
            if tuple(spot[0] for spot in spots[index:index + len(key)]) != key:
                continue
            # "Mark" is a name, "mark" is a word
            if len(key) == 1 and cell[:1].isupper() and not as_written[:1].isupper():
                continue
            add(start, cell, source)
    for match in NUMBER.finditer(text):
        known = private.numbers.get(digits(match.group()))
        if known:
            add(match.start(), known[0], known[1])
        elif looks_private(match.group()):
            add(match.start(), match.group(), "")
    for match in EMAIL.finditer(text):
        if words(match.group()) not in private.by_first_word.get(words(match.group())[0], {}):
            add(match.start(), match.group(), "")
    return sorted(finds, key=lambda find: find.line)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    asked = [Path(item) for item in (sys.argv[1:] if argv is None else argv)]
    team = Path(__file__).resolve().parent
    root = team.parent.parent
    if any(str(item).startswith("-") for item in asked):
        print(__doc__)
        return 2
    try:
        names = json.loads((team / "team.json").read_text(encoding="utf-8-sig")).get("private_files", [])
    except (OSError, ValueError, AttributeError) as error:
        print(f"STOPPED  team.json beside this script cannot be read: {error}")
        return 2
    problems = [f"{name}: is not there" for name in names if not (root / name).exists()]
    secret = [path for name in names if (root / name).exists() for path in files_in(root / name)]
    private, unread, notes = collect(secret, root)
    problems += unread
    hidden = {path.resolve() for path in secret}
    targets = [path for path in sorted(team.glob("*.md"))]
    for item in asked:
        if not item.exists():
            problems.append(f"{item}: is not there")
        targets += files_in(item) if item.exists() else []
    finds, checked = [], []
    for path in dict.fromkeys(path.resolve() for path in targets):
        if path in hidden:
            problems.append(f"{shown(path, root)}: it is one of the private files itself")
            continue
        try:
            text = read(path)
        except Unreadable as error:
            problems.append(f"{shown(path, root)}: {error}")
            continue
        checked.append(path)
        finds += look(text, shown(path, root), private)
    for find in finds:
        what = f"PRIVATE  {find.place}, line {find.line}: {find.hidden}, also in {find.source}" if find.source \
            else f"look at  {find.place}, line {find.line}: {find.hidden}, not in your private files"
        print(what)
    for problem in problems:
        print(f"NOT CHECKED  {problem}")
    for note in notes:
        print(f"note     {note}")
    known = sum(1 for find in finds if find.source)
    entries_known = sum(len(group) for group in private.by_first_word.values()) + len(private.numbers)
    print(f"\n{len(checked)} files checked against {entries_known} private entries: {known or 'no'} private {'entry' if known == 1 else 'entries'} found.")
    if not known:
        print("This finds copies, not meaning. Somebody still has to read the text.")
    return 1 if known else 2 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
