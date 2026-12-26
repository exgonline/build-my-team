#!/usr/bin/env python3
"""Look for private details in files before anybody else sees them.

    python3 check_private.py letter.docx newsletter/       these files, and the team's own notes

It stands in the folder of a team. "private_files" in the team.json beside it says which files are private. Names, addresses, phone
numbers and email addresses from those files are looked for in the files you name. Nothing leaves this computer, nothing is changed, and
what it finds is shown half hidden. Exit code: 0 nothing found, 1 something found, 2 it could not look properly.

A private file must be a list: a spreadsheet, contacts, or a text with one entry on each line. PDF files and pictures cannot be read.
It finds copies, not meaning. "Mrs Okafor" passes when the list says "Margaret Okafor", and "one family can't pay" passes too. So
somebody still reads the text. Python 3.9 or newer, standard library only.
"""
from __future__ import annotations

import csv
import email
import email.policy
import html
import io
import json
import re
import sys
import unicodedata
import zipfile
from bisect import bisect_right
from pathlib import Path
from typing import Iterator, NamedTuple
from xml.etree import ElementTree

TEXT_FILES = {".txt", ".md", ".csv", ".tsv", ".json", ".html", ".htm", ".eml", ".xml", ".yaml", ".yml", ".ics", ".vcf", ""}
MARKUP = {".html", ".htm", ".md", ".xml", ".eml"}
OFFICE_FILES = {
    ".docx": r"word/[^/]+\.xml|docProps/(core|app)\.xml|word/_rels/.*\.rels",
    ".pptx": r"ppt/(slides|notesSlides|comments)/.*\.(xml|rels)|docProps/(core|app)\.xml",
    ".xlsx": r"xl/(comments|threadedComments|persons|worksheets/_rels|drawings).*\.(xml|rels)|docProps/(core|app)\.xml",
    ".odt": r"(content|styles|meta)\.xml", ".ods": r"(styles|meta)\.xml", ".odp": r"(content|styles|meta)\.xml",
}
SHEETS = {".xlsx", ".ods"}
MAX_BYTES = 20_000_000
MAX_REPEATED = 50  # empty cells that an .ods file writes down once
MIN_LETTERS = 4
MIN_WITH_DIGITS = 5  # "M1 1AE"
MIN_DIGITS = 6
PHONE_END = 9  # +44 7700 900123 and 07700 900123 end in the same nine digits
CARD_DIGITS = 13
SHORT_LINE = 6  # words, without numbers and email addresses. A text of such lines is a list
LONG_CELL = 20  # words. A longer cell is a remark, not an entry
SAME_KIND = 3  # a column with this many rows for each different entry may hold kinds, such as "adult"

EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63})+")
RUN = re.compile(r"\+?\(?\d+(?:[\s()./-]{1,3}\d+)*")
GROUP = re.compile(r"\d+")
WORD = re.compile(r"[^\W_]+")
NO_SPACES = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")  # Japanese and Chinese put no spaces between words
INVISIBLE = re.compile("[\u00ad\u200b-\u200f\u2060\ufeff]")
DASHES = re.compile("[\u2010-\u2015\u2212]")
INLINE = re.compile(r"</?(?:a|abbr|b|em|font|i|mark|small|span|strong|sub|sup|u)\b[^<>]*>", re.I)
TITLES = {"mr", "mrs", "ms", "mx", "miss", "dr", "prof", "sir", "rev", "herr", "frau", "mme", "sra"}
FIRST_NAME = re.compile(r"\b(first|given|fore|christian) ?names?\b|\bfirst\b|vorname|prenom|^nombre", re.I)
LAST_NAME = re.compile(r"\b(sur|last|family|second) ?names?\b|\b(last|surname)\b|nachname|apellido|^nom$|achternaam", re.I)
HEADINGS = re.compile(
    r"(?:(?:full|the|of|and|no|number|names?|surname|forename|first|last|e-?mail|mail|phone|telephone|tel|mobile|address|street|town|city|post ?code|zip|kind|type|status|role|group|"
    r"category|notes?|remarks?|comments?|date|born|birthday|age|member|customer|client|person|who|vorname|nachname|telefon|adresse|strasse|nom|prenom|"
    r"nombre|apellidos?|telefono|direccion|achternaam)\W*)+", re.I)


class Unreadable(Exception):
    pass


class Entry(NamedTuple):
    text: str
    source: str
    weak: bool = False
    """A first name alone: worth a look, and no proof"""


class Find(NamedTuple):
    place: str
    line: int
    hidden: str
    source: str
    """The private file it also stands in, or an empty text when it only looks private"""


# Reading files


def plain(text: str) -> str:
    """One way of writing for both sides: no accents, no invisible signs, one kind of dash. Lines stay where they are."""
    text = INVISIBLE.sub("", unicodedata.normalize("NFKD", text))
    return DASHES.sub("-", "".join(sign for sign in text if not unicodedata.combining(sign)))


def without_markup(text: str) -> str:
    text = re.sub(r"<[^<>]*>", lambda tag: "\n" * tag.group().count("\n") or " ", INLINE.sub("", text))
    return html.unescape(re.sub(r"(\*\*|\*|~~)(?=\S)|(?<=\S)(\*\*|\*|~~)", "", text))


def parts_of(path: Path, wanted: str) -> Iterator[tuple[str, bytes]]:
    try:
        with zipfile.ZipFile(path) as archive:
            for info in archive.infolist():
                if re.fullmatch(wanted, info.filename):
                    if info.file_size > MAX_BYTES:
                        raise Unreadable("it is too large")
                    yield info.filename, archive.read(info)
    except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError, zipfile.LargeZipFile):
        raise Unreadable("it is damaged, locked with a password, or no real office file") from None


def tree(data: bytes) -> ElementTree.Element:
    if b"<!DOCTYPE" in data:
        raise Unreadable("it is not an ordinary office file")
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError:
        raise Unreadable("it is damaged") from None
    # The short names are enough, and older and newer programs write different long ones
    for element in root.iter():
        element.tag = str(element.tag).rpartition("}")[2]
    return root


def letters(element: ElementTree.Element, tag: str) -> str:
    return "".join("".join(part.itertext()) for part in element.iter(tag))


def excel_sheets(path: Path) -> list[list[list[str]]]:
    files = dict(parts_of(path, r"xl/sharedStrings\.xml|xl/worksheets/[^/]+\.xml"))
    shared = [letters(item, "t") for item in tree(files.pop("xl/sharedStrings.xml")).iter("si")] if "xl/sharedStrings.xml" in files else []
    sheets = []
    for name in sorted(files):
        rows = []
        for row in tree(files[name]).iter("row"):
            cells = {}
            for place, cell in enumerate(row.iter("c")):
                value = cell.findtext("v") or ""
                if cell.get("t") == "s" and value.isdigit():
                    value = shared[int(value)] if int(value) < len(shared) else ""
                cells[re.sub(r"\d", "", cell.get("r", "")) or f"~{place:04d}"] = value or letters(cell, "t")
            rows.append(cells)
        columns = sorted({column for row in rows for column in row}, key=lambda column: (len(column), column))
        sheets.append([[row.get(column, "") for column in columns] for row in rows])
    if not sheets:
        raise Unreadable("it has no sheets")
    return sheets


def open_office_sheets(path: Path) -> list[list[list[str]]]:
    sheets = []
    repeated = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}number-columns-repeated"
    for _, data in parts_of(path, r"content\.xml"):
        for sheet in tree(data).iter("table"):
            rows = []
            for row in sheet.iter("table-row"):
                cells: list[str] = []
                for cell in row.iter("table-cell"):
                    text = "\n".join("".join(line.itertext()) for line in cell.iter("p"))
                    cells += [text] * min(int(cell.get(repeated, "1")), MAX_REPEATED)
                rows.append(cells)
            sheets.append(rows)
    if not sheets:
        raise Unreadable("it has no sheets")
    return sheets


def office_text(path: Path) -> str:
    kind, texts = path.suffix.lower(), []
    found = list(parts_of(path, OFFICE_FILES[kind]))
    if kind not in SHEETS and not any(not name.startswith("docProps/") for name, _ in found):
        raise Unreadable("no text was found in it")
    for name, data in found:
        text = data.decode("utf-8", errors="replace")
        if name.endswith(".rels"):
            texts += re.findall(r'"mailto:([^"?]+)', text)
            continue
        # The end of a paragraph, a cell or a line starts a new line. Everything else in <> goes, also inside a word
        text = re.sub(r"</(?:\w+:)?(?:p|h|si|c|row|creator|lastModifiedBy|title|subject|keywords)>|<(?:\w+:)?(?:br|tab|s|line-break)\b[^>]*/>", "\n", text)
        texts.append(html.unescape(re.sub(r"<[^>]*>", "", text)))
    if kind in SHEETS:
        sheets = excel_sheets(path) if kind == ".xlsx" else open_office_sheets(path)
        texts = ["\n".join("\t".join(row) for row in sheet) for sheet in sheets] + texts
    return "\n".join(texts)


def decoded(data: bytes) -> str:
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    if b"\0" in data[:400]:
        if len(data) % 2 or data[:400].count(b"\0") < len(data[:400]) // 4:
            raise Unreadable("it is no text file")
        return data.decode("utf-16-be" if data[0] == 0 else "utf-16-le", errors="replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def mail_text(data: bytes) -> str:
    message = email.message_from_bytes(data, policy=email.policy.default)
    texts = [f"{name}: {value}" for name, value in message.items() if name.lower() in ("from", "to", "cc", "bcc", "subject", "reply-to")]
    for part in message.walk():
        if part.get_content_maintype() == "text":
            texts.append(str(part.get_content()))
        elif not part.is_multipart():
            raise Unreadable("it has an attachment: save that and name it too")
    return "\n".join(texts)


def read(path: Path) -> str:
    kind = path.suffix.lower()
    if kind in OFFICE_FILES:
        return office_text(path)
    if kind not in TEXT_FILES:
        raise Unreadable(f"{kind} files cannot be read here")
    try:
        if path.stat().st_size > MAX_BYTES:
            raise Unreadable("it is too large")
        data = path.read_bytes()
    except OSError as error:
        raise Unreadable(error.strerror or "it cannot be opened") from None
    if kind == ".eml":
        return mail_text(data)
    text = decoded(data)
    if kind == ".json":
        try:
            return json.dumps(json.loads(text), ensure_ascii=False, indent=1).replace("\\n", " ")
        except ValueError:
            return text
    return text


def files_in(path: Path) -> Iterator[Path]:
    if path.is_dir():
        yield from sorted(item for item in path.rglob("*") if item.is_file() and not item.name.startswith("."))
    else:
        yield path


# The private lists


def words(text: str) -> tuple[str, ...]:
    return tuple(WORD.findall(plain(text).casefold()))


def leaves(value: object) -> Iterator[str]:
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            yield from leaves(item)
    elif isinstance(value, (str, int)) and not isinstance(value, bool):
        yield str(value)


def rest_of(line: str) -> str:
    """A line without its number or sign in front, and without email addresses and phone numbers"""
    line = re.sub(r"^\s*(?:[-*+\u2022]|\d{1,4}[.)])\s+", "", line)
    return EMAIL.sub(" ", RUN.sub(lambda run: " " if len(re.sub(r"\D", "", run.group())) >= MIN_DIGITS else run.group(), DASHES.sub("-", line))).strip(" \t-:,;|")


def tables(path: Path) -> list[list[list[str]]]:
    """The rows of every list in a file, and nothing for running text."""
    kind = path.suffix.lower()
    if kind == ".xlsx":
        return excel_sheets(path)
    if kind == ".ods":
        return open_office_sheets(path)
    text = read(path)
    if kind in (".csv", ".tsv"):
        mark = "\t" if kind == ".tsv" else max("\t;,|", key=text[:4000].count)
        return [list(csv.reader(io.StringIO(text), delimiter=mark))]
    if kind == ".json":
        try:
            return [[[leaf] for leaf in leaves(json.loads(text))]]
        except ValueError:
            return []
    if kind == ".vcf":
        fields = re.findall(r"^(?:\w+\.)?(FN|ADR|NICKNAME)[^:\n]*:(.*)$", re.sub(r"\r?\n[ \t]", "", text), re.M | re.I)
        return [[[" ".join(value.replace("\\,", ",").split(";")).strip()] for _, value in fields]]
    lines = [line for line in text.splitlines() if line.strip()]
    piped = [line.strip().strip("|").split("|") for line in lines if line.count("|") >= 2 and not re.fullmatch(r"[\s|:-]+", line)]
    if piped:
        return [piped]
    short = [line for line in lines if len(words(rest_of(line))) <= SHORT_LINE and not re.search(r"\w[.!?]\s*$", line)]
    if lines and len(short) >= 0.9 * len(lines):
        return [[[part] for line in lines for part in (rest_of(line), *re.split(r"\s+-+\s+|[:\t]", rest_of(line)))]]
    return []


def is_kind(heading: str, cells: list[str]) -> bool:
    """A column such as "adult, adult, child". Repeated names and addresses are no kinds: a customer can stand in a list ten times."""
    different = set(cells)
    if re.search(r"names?$", heading, re.I) or LAST_NAME.search(heading) or len(cells) < SAME_KIND * len(different):
        return False
    return not any(re.search(r"\d", cell) or (len(words(cell)) > 1 and cell == cell.title()) for cell in different)


def variants(cell: str) -> Iterator[str]:
    """The same entry as people write it"""
    yield cell
    pieces = [piece.strip() for piece in re.split(r"[,;\n]", cell) if piece.strip()]
    if len(pieces) > 1:
        # "12 High Street, Leeds" gives the street
        yield from (piece for piece in pieces if re.search(r"\d", piece) and len(re.sub(r"\W", "", piece)) > MIN_WITH_DIGITS)
    if len(pieces) == 2:
        yield f"{pieces[1]} {pieces[0]}"
    name = [word for word in re.split(r"[\s,]+", cell) if word.casefold().rstrip(".") not in TITLES]
    if not re.search(r"\d", cell) and 2 <= len(name) <= 4 and len(pieces) <= 2 and all(word[:1].isupper() for word in name):
        yield " ".join(name)
        yield f"{name[0]} {name[-1]}"


def entries(rows: list[list[str]], source: str) -> tuple[list[Entry], list[str]]:
    """What to look for, and what was left out"""
    rows = [[cell.strip() for cell in row] for row in rows if any(cell.strip() for cell in row)]
    first = [plain(cell) for cell in rows[0]] if rows else []
    # The whole cell must be a heading: somebody may be called John Street
    headings = [bool(HEADINGS.fullmatch(cell)) for cell in first if cell]
    has_headings = (any(headings) if len(rows) > 1 else all(headings)) and not any(re.search(r"\d|@", cell) for cell in first)
    head, body = (first, rows[1:]) if has_headings else ([], rows)
    found, notes, columns = [], [], {}
    for column in range(max(map(len, body), default=0)):
        heading = head[column] if column < len(head) else ""
        cells = [row[column] for row in body if column < len(row) and row[column]]
        if FIRST_NAME.search(heading):
            columns["first"] = column
        elif LAST_NAME.search(heading):
            columns["last"] = column
        if is_kind(heading, cells):
            notes.append(f"column {column + 1} of a list in {source} was left out: it seems to hold kinds, such as \"adult\", and no persons")
            continue
        for cell in dict.fromkeys(cells):
            alone = columns.get("first") == column and len(words(cell)) == 1
            found += [Entry(text, source, alone) for text in variants(cell)]
    if len(columns) == 2:
        for row in body:
            both = [row[columns[name]] if columns[name] < len(row) else "" for name in ("first", "last")]
            if all(both):
                found += [Entry(" ".join(both), source), Entry(" ".join(reversed(both)), source)]
    return found, notes


class Private:
    def __init__(self) -> None:
        self.by_first_word: dict[str, dict[tuple[str, ...], Entry]] = {}
        self.no_spaces: dict[str, Entry] = {}
        self.numbers: dict[str, Entry] = {}
        self.emails: dict[str, Entry] = {}

    def __len__(self) -> int:
        return sum(map(len, self.by_first_word.values())) + len(self.no_spaces) + len(self.numbers) + len(self.emails)

    def add(self, entry: Entry) -> bool:
        """False when the entry is too short to look for"""
        key = words(entry.text)
        solid = "".join(key)
        if NO_SPACES.search(solid):
            if len(solid) > 1:
                self.no_spaces.setdefault(solid, entry)
            return len(solid) > 1
        if solid.isdigit() or not solid:
            return True  # numbers have their own way in
        if len(key) > LONG_CELL:
            return True
        letters_in = len(re.sub(r"\d", "", solid))
        if letters_in < MIN_LETTERS and not (letters_in < len(solid) and len(solid) >= MIN_WITH_DIGITS):
            return False
        known = self.by_first_word.setdefault(key[0], {})
        if key not in known or known[key].weak:
            known[key] = entry
        return True

    def add_from_text(self, text: str, source: str) -> int:
        """How many email addresses and numbers it holds"""
        text, count = plain(text), 0
        for match in EMAIL.finditer(text):
            self.emails.setdefault(match.group().casefold(), Entry(match.group(), source))
            count += 1
        for match in RUN.finditer(EMAIL.sub(" ", text)):
            digits = re.sub(r"\D", "", match.group())
            if len(digits) >= MIN_DIGITS:
                self.numbers.setdefault(digits[-PHONE_END:], Entry(match.group(), source))
                count += 1
        return count


def collect(root: Path, names: list[str]) -> tuple[Private, set[Path], list[str], list[str]]:
    """The private entries, their files, what could not be read, and what was left out. A file's own name may be private: it is never shown."""
    private, files, problems, notes = Private(), set(), [], []
    for name in names:
        inside = list(files_in(root / name)) if (root / name).exists() else []
        if not inside:
            problems.append(f"{name}: is not there, or is empty")
        for path in inside:
            files.add(path.resolve())
            usable, short, kind = 0, 0, f"a {path.suffix or 'nameless'} file in {name}"
            try:
                lists = tables(path)
                # Cell by cell, so that two numbers side by side stay two
                cells = [cell for rows in lists for row in rows for cell in row]
                for text in [*cells, *([read(path)] if path.suffix.lower() not in {".csv", ".tsv", ".xlsx", ".ods"} else [])]:
                    usable += private.add_from_text(text, name)
            except (Unreadable, csv.Error) as error:
                problems.append(f"{kind}: {error if isinstance(error, Unreadable) else 'it is damaged'}")
                continue
            for rows in lists:
                found, left_out = entries(rows, name)
                notes += left_out
                kept = sum(private.add(entry) for entry in found)
                usable += sum(1 for entry in found if WORD.search(entry.text) and not entry.text.isdigit()) - (len(found) - kept)
                short += len(found) - kept
            if short:
                notes.append(f"in {name}, very short entries such as \"Ann\" are not looked for alone")
            if not usable:
                problems.append(f"{kind}: " + ("there is nothing in it to compare" if lists else "it is running text and no list, so there is nothing to compare"))
            elif not lists:
                notes.append(f"{kind} is running text: only its email addresses and long numbers are compared, no names")
    return private, files, problems, list(dict.fromkeys(notes))


# Looking


def hide(text: str) -> str:
    """Enough to find it in the file, and too little to give it away here."""
    digits = re.sub(r"\D", "", text)
    if RUN.fullmatch(text.strip()):
        return f"a number that ends in {digits[-2:]}"
    return re.sub(r"[^\W_]+", lambda word: word[0][0] + "***", text)


def looks_private(number: str) -> bool:
    """A phone number or a card, and not a date with a time."""
    length = len(re.sub(r"\D", "", number))
    return length >= CARD_DIGITS or (length >= PHONE_END and number.lstrip("(")[:1] in ("+", "0"))


def known_in(run: str, private: Private, lengths: list[int]) -> list[Entry]:
    """Known numbers in a row of digits. They end where a group ends, so "07700 900123 9am" is found and a longer number is not."""
    digits, found = "", []
    starts = set()
    for group in GROUP.finditer(run):
        starts.add(len(digits))
        digits += group.group()
        for length in lengths:
            begin = len(digits) - length
            if begin >= 0 and (length == PHONE_END or begin in starts) and digits[begin:] in private.numbers:
                found.append(private.numbers[digits[begin:]])
    return found


def look(raw: str, place: str, private: Private, markup: bool) -> list[Find]:
    text = plain(without_markup(raw)) if markup else plain(raw)
    finds: list[Find] = []
    line_starts = [match.end() for match in re.finditer("\n", text)]
    lengths = sorted({len(number) for number in private.numbers})

    def add(start: int, value: str, source: str) -> None:
        finds.append(Find(place, bisect_right(line_starts, start) + 1, hide(value), source))

    spots = [(match.group().casefold(), match.start(), match.group()) for match in WORD.finditer(text)]
    for index, (word, start, as_written) in enumerate(spots):
        for key, entry in private.by_first_word.get(word, {}).items():
            if tuple(spot[0] for spot in spots[index:index + len(key)]) != key:
                continue
            # "Mark" is a name, "mark" is a word
            if len(key) == 1 and entry.text[:1].isupper() and not as_written[:1].isupper():
                continue
            add(start, entry.text, "" if entry.weak else entry.source)
    small = text.casefold() if private.no_spaces else ""
    for solid, entry in private.no_spaces.items():
        if solid in small:
            add(small.index(solid), entry.text, entry.source)
    for match in RUN.finditer(EMAIL.sub(lambda mail: " " * len(mail.group()), text)):
        known = known_in(match.group(), private, lengths)
        for entry in known:
            add(match.start(), entry.text, entry.source)
        if not known and looks_private(match.group()):
            add(match.start(), match.group(), "")
    # Also in the raw text: an address can stand inside a link
    for source_text in (text, plain(html.unescape(raw))) if markup else (text,):
        for match in EMAIL.finditer(source_text):
            entry = private.emails.get(match.group().casefold())
            line = source_text.count("\n", 0, match.start()) + 1
            finds.append(Find(place, line, hide(match.group()), entry.source if entry else ""))
    return sorted(dict.fromkeys(finds), key=lambda find: find.line)


def shown(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return str(path)


def check(asked: list[Path], team: Path) -> int:
    root = team.parent.parent
    try:
        names = json.loads((team / "team.json").read_text(encoding="utf-8-sig")).get("private_files", [])
    except (OSError, ValueError, AttributeError):
        print("STOPPED  team.json beside this script cannot be read")
        return 2
    private, hidden, problems, notes = collect(root, names)
    if not len(private):
        problems.append("there is no private entry to compare with")
    targets = sorted(team.glob("*.md"))
    for item in asked:
        inside = list(files_in(item)) if item.exists() else []
        if not inside:
            problems.append(f"{item}: is not there, or is empty")
        targets += inside
    finds, checked = [], 0
    for path in dict.fromkeys(path.resolve() for path in targets):
        if path in hidden:
            problems.append("one of the files you named is itself private")
            continue
        try:
            text = read(path)
        except Unreadable as error:
            problems.append(f"{shown(path, root)}: {error}")
            continue
        checked += 1
        finds += look(text, shown(path, root), private, path.suffix.lower() in MARKUP)
    for find in finds:
        what = f"PRIVATE  {find.place}, line {find.line}: {find.hidden}, also in {find.source}" if find.source \
            else f"look at  {find.place}, line {find.line}: {find.hidden}, not proven to be private"
        print(what)
    for problem in problems:
        print(f"NOT CHECKED  {problem}")
    for note in notes:
        print(f"note     {note}")
    known = sum(1 for find in finds if find.source)
    print(f"\n{checked} files compared with {len(private)} private entries: {known or 'no'} private {'entry' if known == 1 else 'entries'} found"
          + (", but not everything could be checked." if problems else "."))
    if not known:
        print("This finds copies, not meaning. Somebody still has to read the text.")
    return 1 if known else 2 if problems else 0


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    asked = [Path(item) for item in (sys.argv[1:] if argv is None else argv)]
    if any(str(item).startswith("-") for item in asked):
        print(__doc__)
        return 2
    try:
        return check(asked, Path(__file__).resolve().parent)
    except Exception as error:  # an unknown fault must never look like "nothing found", nor show what stands in a private file
        print(f"STOPPED  a fault in this script ({type(error).__name__}). Nothing was checked: read the text yourself.")
        return 2


if __name__ == "__main__":
    sys.exit(main())
