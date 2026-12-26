"""The check for private details, the check-up and the picture page."""
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from html.parser import HTMLParser
from pathlib import Path

from test_build_team import build_team, changed, example

MEMBERS = "Name,Surname,Email,Phone,Address,Kind\n" \
    "Margaret Okafor,Okafor,m.okafor@example.org,07700 900123,\"12 High Street, Leeds\",adult\n" \
    "\"Ash, Mark\",Ash,mark@example.org,07700 900456,3 Mill Lane,adult\n" \
    "Ben Okafor,Okafor,,,,child\nTom Okafor,Okafor,,,,child\nJo Lund,Lund,,,,child\nAl Hart,Hart,,,,adult\n"


def excel(path, rows):
    strings = [cell for row in rows for cell in row]
    space = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    count = iter(range(len(strings)))
    body = "".join("<row>" + "".join(f'<c r="{chr(65 + at)}{line}" t="s"><v>{next(count)}</v></c>' for at, _ in enumerate(row)) + "</row>" for line, row in enumerate(rows, 1))
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("xl/sharedStrings.xml", f"<sst {space}>" + "".join(f"<si><t>{text}</t></si>" for text in strings) + "</sst>")
        archive.writestr("xl/worksheets/sheet1.xml", f"<worksheet {space}><sheetData>{body}</sheetData></worksheet>")


class InAProject(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


class PrivateDetails(InAProject):
    TEAM = "team/club-newsletter"

    def setUp(self):
        super().setUp()
        self.write("members/list.csv", MEMBERS)
        self.plan = changed(lambda p: p.update(private_files=["members/"]), "newsletter")
        build_team.build(self.plan, self.root, False)

    def look(self, *names):
        """Run as the team does: the copy in the team's folder, from the project, without the skill"""
        done = subprocess.run([sys.executable, "-I", f"{self.TEAM}/check_private.py", *names], cwd=self.root, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(done.stderr, "")
        return done.returncode, done.stdout

    def test_copies_are_found_however_they_are_written(self):
        for text in ("MARGARET  okafor".title(), "Margaret\nOkafor", "Mark Ash won", "mail M.Okafor@Example.org", "ring +44 7700 900456", "ring (07700) 900-456",
                     "she lives at 12 high street", "the Okafor family"):
            with self.subTest(text):
                self.write("issue.md", text)
                code, shown = self.look("issue.md")
                self.assertEqual(code, 1, shown)
                self.assertIn("PRIVATE  issue.md, line", shown)
                self.assertIn("also in members/", shown)
                self.assertNotIn("list.csv", shown)

    def test_what_it_finds_is_not_given_away(self):
        self.write("issue.md", "Margaret Okafor, 07700 900123, m.okafor@example.org, 12 High Street")
        shown = self.look("issue.md")[1].casefold()
        for secret in ("margaret", "okafor", "900123", "0123", "high"):
            self.assertNotIn(secret, shown)

    def test_ordinary_words_dates_and_kinds_are_left_alone(self):
        self.write("issue.md", "Every adult and child is welcome on 14.06.2027 18.00. Mark the date. The harts ran. Ref 2027-06-14 100")
        self.assertEqual(self.look("issue.md")[0], 0, self.look("issue.md"))

    def test_kinds_and_remarks_in_a_list_are_no_persons(self):
        rows = [f"Person{chr(65 + at)} Longname,Adult,First name only" for at in range(8)] + ["Zed Zimmer,Junior,Please ring first because she works at night and sleeps"]
        self.write("members/list.csv", "\n".join(["Who,Kind,How to name them", *rows]))
        self.write("issue.md", "Junior open day. Adult fees go up. First name only.")
        self.assertEqual(self.look("issue.md")[0], 0, self.look("issue.md"))
        self.write("members/list.csv", "First name,Surname\n" + "".join(f"{name},Okafor\n" for name in ("Ada", "Ben", "Cleo", "Dan")))
        self.write("issue.md", "Thanks to the Okafor family")
        self.assertEqual(self.look("issue.md")[0], 1)

    def test_a_number_nobody_knows_is_shown_but_does_not_count(self):
        self.write("issue.md", "Ring the hall: 0113 496 0000")
        code, shown = self.look("issue.md")
        self.assertEqual(code, 0)
        self.assertIn("look at  issue.md, line 1: a number that ends in 00", shown)

    def test_the_teams_own_notes_are_always_checked(self):
        (self.root / self.TEAM / "NOW.md").write_text("Waiting for Margaret Okafor", encoding="utf-8")
        code, shown = self.look()
        self.assertEqual(code, 1)
        self.assertIn(f"{self.TEAM}/NOW.md, line 1", shown)

    def test_it_never_says_all_is_well_when_it_could_not_look(self):
        self.write("photo.jpg", "x")
        self.write("broken.docx", "not a zip")
        for name in ("photo.jpg", "broken.docx", "nowhere.md", "members/list.csv"):
            with self.subTest(name):
                code, shown = self.look(name)
                self.assertEqual(code, 2)
                self.assertIn("NOT CHECKED", shown)
        self.write("ok.md", "Nothing here")
        self.write("members/notes.txt", "This is a long story about somebody who would rather not be named in a newsletter.")
        code, shown = self.look("ok.md")
        self.assertEqual(code, 2)
        self.assertIn("nothing to compare", shown)
        self.write("members/notes.txt", "This is a long story about somebody. Ring first, on 07700 900555, and be kind to them please.")
        code, shown = self.look("ok.md")
        self.assertEqual(code, 0)
        self.assertIn("is running text: only its email addresses and long numbers", shown)

    def test_word_and_excel_files_and_plain_lists(self):
        excel(self.root / "members/more.xlsx", [["Name", "Kind"], ["Petra Lindqvist", "adult"], ["Olu Adeyemi", "adult"]])
        self.write("members/short.txt", "Grace Whitlock\n- Ivan Petrov\n")
        with zipfile.ZipFile(self.root / "issue.docx", "w") as archive:
            archive.writestr("word/document.xml", "<w:p><w:r><w:t>Thanks to Petra Lind</w:t></w:r><w:r><w:t>qvist &amp; Ivan Petrov</w:t></w:r></w:p>")
        code, shown = self.look("issue.docx")
        self.assertEqual((code, shown.count("PRIVATE  issue.docx")), (1, 2), shown)
        excel(self.root / "out.xlsx", [["Who"], ["Grace Whitlock"]])
        self.assertEqual(self.look("out.xlsx")[0], 1)

    def found(self, listed, written, private="list.csv", public="issue.md"):
        for old in (self.root / "members").iterdir():
            old.unlink()
        (self.root / "members" / private).write_bytes(listed if isinstance(listed, bytes) else listed.encode())
        (self.root / public).write_bytes(written if isinstance(written, bytes) else written.encode())
        code, shown = self.look(public)
        self.assertNotIn("STOPPED", shown)
        return code, shown

    def test_a_listed_entry_never_passes_in_silence(self):
        table = "Name,Phone,Address\nMargaret Okafor,07700 900123,\"Flat 2, 12 High Street, Old Town, Leeds, West Yorkshire, LS1 1AA\"\nJosé Núñez,612345,M1 1AE\n"
        cases = [
            (table, "ring 07700 900123 9am to 5pm"), (table, "07700 900123 (24 hours)"), (table, "07700 900123 / 0113 496 0000"), (table, "0113 496 0000, 07700 900123"),
            (table, "07700\u2013900123"), (table, "ring 612345 now"), (table, "at M1 1AE"), (table, "come to 12 High Street"),
            (table, "at Flat 2, 12 High Street, Old Town, Leeds, West Yorkshire, LS1 1AA"),
            (table, "_Margaret Okafor_"), (table, "**Margaret** Okafor"), (table, "__Margaret Okafor__"), (table, "Jose Nunez"), (table, "Jose\u0301 Nu\u0301n\u0303ez"),
            (table, "Mar\u00adgaret Okafor"), (table, "Margaret&nbsp;Okafor"), (table, "Jos&eacute; N&uacute;&ntilde;ez"), (table, "Margaret's friend, Margaret Okafor's dog"),
            ("Margaret Okafor,adult\nBen Lund,adult\n", "Margaret Okafor"),
            ("Customer,Sum\n" + "Margaret Okafor,12\n" * 5, "Margaret Okafor"),
            ("Customer|Town\nMargaret Okafor|Leeds\n", "Margaret Okafor"), ("Customer;Town\nMargaret Okafor;Leeds\n", "Margaret Okafor"),
            ("First name,Surname\nAnn,Lee\nBo,Ek\n", "Thanks to Ann Lee"), ("First name,Surname\nAnn,Lee\nBo,Ek\n", "Lee, Ann"),
            ("Who\nMrs Margaret Okafor\n", "Margaret Okafor"), ("Who\nMargaret Anne Okafor\n", "Margaret Okafor"),
            ("Name\n王小明\n", "谢谢王小明的帮助"), (table.encode("utf-16"), "Margaret Okafor"), (table.encode("utf-16-le"), "Margaret Okafor"),
        ]
        for listed, written in cases:
            with self.subTest(written=written, listed=listed[:40]):
                code, shown = self.found(listed, written)
                self.assertEqual(code, 1, shown)

    def test_other_kinds_of_lists(self):
        for name, listed in {
            "a.vcf": "BEGIN:VCARD\nFN:Margaret Okafor\nTEL:07700 900123\nEND:VCARD\n", "a.txt": "Margaret Okafor 07700 900123\nBen Lund 07700 900124\n",
            "b.txt": "1. Margaret Okafor - chair\n2. Ben Lund - secretary\n", "a.md": "| Name | Phone |\n|---|---|\n| Margaret Okafor | 07700 900123 |\n",
            "a.json": '[{"name": "Margaret Okafor", "phone": "07700 900123"}]',
        }.items():
            with self.subTest(name):
                self.assertEqual(self.found(listed, "Margaret Okafor", name)[0], 1)
                if "0123" in listed:
                    self.assertEqual(self.found(listed, "ring 07700 900123", name)[0], 1)

    def test_other_kinds_of_results(self):
        listed = "Name,Email\nMargaret Okafor,m.okafor@example.org\n"
        for name, written in {
            "a.html": "<p><b>Margaret</b> Okafor</p>", "b.html": '<a href="mailto:m.okafor@example.org">Write</a>', "a.json": '{"who": "Margaret \\u004fkafor"}',
            "a.eml": "Subject: x\nContent-Type: text/plain; charset=utf-8\nContent-Transfer-Encoding: quoted-printable\n\nMargaret Oka=\nfor\n",
        }.items():
            with self.subTest(name):
                self.assertEqual(self.found(listed, written, public=name)[0], 1)

    def test_a_result_that_cannot_be_read_is_never_all_right(self):
        attached = "Subject: x\nMIME-Version: 1.0\nContent-Type: multipart/mixed; boundary=b\n\n--b\nContent-Type: text/plain\n\nHello\n--b\nContent-Type: application/pdf\n\nx\n--b--\n"
        for name, written in {"a.eml": attached, "a.rtf": "{\\rtf1 x}", "a.pdf": "x", "a.txt": b"\0\1\2\0\7"}.items():
            with self.subTest(name):
                self.assertEqual(self.found(MEMBERS, written, public=name)[0], 2)

    def test_a_private_file_without_entries_is_never_all_right(self):
        for name, listed in {"a.csv": "Name,Phone\n", "b.csv": "", "a.pdf": "x", "a.xlsx": "x", "a.ods": "x", "a.docx": "x"}.items():
            with self.subTest(name):
                code, shown = self.found(listed, "Hello", name)
                self.assertEqual(code, 2)
                self.assertIn("NOT CHECKED", shown)
        (self.root / "members/a.docx").unlink()
        self.assertEqual(self.look("issue.md")[0], 2)
        (self.root / "members").rmdir()
        self.assertEqual(self.look("issue.md")[0], 2)

    def test_a_column_that_is_left_out_is_named(self):
        code, shown = self.found(MEMBERS, "An adult")
        self.assertEqual(code, 0)
        self.assertIn("column 6 of a list in members/ was left out", shown)

    def test_a_private_file_name_and_a_damaged_file_give_nothing_away(self):
        for listed in ("Margaret Okafor", "x", b"\0\1"):
            for name in ("Margaret Okafor.txt", "Margaret Okafor.xlsx", "Margaret Okafor.pdf"):
                shown = self.found(listed, "Margaret Okafor", name)[1]
                self.assertNotIn("Margaret", shown)

    def test_strange_text_does_not_stop_it(self):
        for text in ("+@-.-", "a" * 200_000, "1" * 200_000, "1 " * 50_000, "@" * 50_000, "a@" * 50_000, "<" * 50_000, "\n" * 50_000, "- " * 50_000):
            with self.subTest(text[:5]):
                begin = time.time()
                self.assertEqual(self.found(MEMBERS, text)[0], 0)
                self.assertLess(time.time() - begin, 5)

    def test_a_first_name_alone_is_worth_a_look_and_no_proof(self):
        code, shown = self.found("First name,Surname\nMargaret,Okafor\n", "Thanks to Margaret")
        self.assertEqual(code, 0)
        self.assertIn("look at  issue.md, line 1: M***", shown)

    def test_a_longer_number_that_only_holds_a_listed_one_is_no_find(self):
        self.assertEqual(self.found("Name,Phone\nMargaret Okafor,612345\n", "Order 99612345 and 6123456")[0], 0)

    def test_an_open_document_list(self):
        space = 'xmlns:t="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:x="urn:oasis:names:tc:opendocument:xmlns:text:1.0"'
        rows = [["Who", "Remark"], ["Margaret Okafor", "She would rather be rung in the evening"]]
        body = "".join("<t:table-row>" + "".join(f"<t:table-cell><x:p>{cell}</x:p></t:table-cell>" for cell in row) + '<t:table-cell t:number-columns-repeated="1000"/></t:table-row>' for row in rows)
        for old in (self.root / "members").iterdir():
            old.unlink()
        with zipfile.ZipFile(self.root / "members/list.ods", "w") as archive:
            archive.writestr("content.xml", f"<root {space}><t:table>{body}</t:table></root>")
        self.write("issue.md", "Margaret Okafor")
        self.assertEqual(self.look("issue.md")[0], 1)

    def test_a_name_with_anything_beside_it(self):
        lines = ["Margaret Okafor, chair", "Margaret Okafor, Leeds", "Margaret Okafor, 12 High Street", "Margaret Okafor (chair)", "Margaret Okafor | chair", "1 Margaret Okafor",
                 "- [x] Margaret Okafor", "- [ ] Margaret Okafor", "<li>Margaret Okafor</li>", "Margaret Okafor, 12 High Street, Leeds, West Yorkshire, LS1 1AA", "chair: Margaret Okafor"]
        for line in lines:
            for name in ("list.txt", "list.md"):
                if line.startswith("<") and name.endswith("txt"):
                    continue
                with self.subTest(line=line, name=name):
                    self.assertEqual(self.found(f"{line}\n", "Thanks to Margaret Okafor", name)[0], 1)
        for cell in ("Margaret Okafor (treasurer)", "Margaret Okafor & Ben Lund", "\"Margaret Okafor, Ben Lund\"", "\"Lund, Ben and Margaret Okafor\"", "Dr. Margaret Okafor"):
            with self.subTest(cell):
                self.assertEqual(self.found(f"Name,Paid\n{cell},yes\n", "Thanks to Margaret Okafor")[0], 1)

    def test_lists_as_programs_and_people_write_them(self):
        okafor, ring = "Thanks to Margaret Okafor", "ring 07700 900123"
        cases = [
            ("Margaret Okafor;Flat 2, 12 High Street, Leeds\n", okafor), ("Name;Address\nMargaret Okafor;Flat 2, 12 High Street, Leeds\nBen Lund;3 Mill Lane, Leeds\n", okafor),
            ("Margaret Okafor,member\nBen Lund,member\n", okafor), ("Name,Phone\n\"Ben,1\nMargaret Okafor,2\n", okafor),
            ("Name,Phone\nBen Lund,07700 900123 / 0113 496 0000\n", ring), ("Name,Phone\nBen Lund,07700 900123 / 0113 496 0000\n", "0113 496 0000"),
            ("Name,Phone\nBen Lund,07700 900123 (2024)\n", ring), ("Name,Phone\nBen Lund,07700 900123 12 High Street\n", ring), ("Name,Phone\nBen Lund,612345 / 612346\n", "612345"),
            ("First name,Last name,Last payment\nAnn,Lee,May\n", "Thanks to Ann Lee"), ("Child first name,Child surname,Parent surname\nAnn,Lee,Moe\n", "Thanks to Ann Lee"),
            ("Name,Address\nBen Lund,12 High Street Leeds LS1 1AA\n", "at 12 High Street"), ("Name,Address\nBen Lund,\"Leeds LS13 2AB\"\n", "at LS13 2AB"),
            ("Name\nMargaret Okafor\n", "Okafor, Margaret"), ("Name\nJens Møller\n", "Jens Moller"),
        ]
        for listed, written in cases:
            with self.subTest(listed=listed, written=written):
                code, shown = self.found(listed, written)
                self.assertEqual(code, 1, shown)
        for name, listed in {"a.json": '{"Margaret Okafor": "chair"}', "a.vcf": "BEGIN:VCARD\nN:Okafor;Margaret;;;\nEND:VCARD\n",
                             "b.vcf": "FN;ENCODING=QUOTED-PRINTABLE:Margaret Oka=66or\n"}.items():
            with self.subTest(name):
                self.assertEqual(self.found(listed, okafor, name)[0], 1)
        self.assertEqual(self.found("FN:Ben Lund\nADR:;;12 High Street;Leeds;;LS1 1AA;\n", "at 12 High Street", "c.vcf")[0], 1)

    def test_headings_as_schools_clubs_and_shops_write_them(self):
        for listed in ("Title,First name,Surname,Address line 1,Address line 2,Phone 1\nMs,Ann,Lee,3 Mill Lane,Leeds,07700 900123\n", "First name,Last name,Email 1,Email 2\nAnn,Lee,,\n",
                       "Membership no,Forename,Surname,Email,Consent,Medical,Lesson\n12,Ann,Lee,,yes,Asthma,Piano\n"):
            with self.subTest(listed):
                self.assertEqual(self.found(listed, "Thanks to Ann Lee")[0], 1)
                self.assertEqual(self.found(listed, "Medical, Phone 1, Email 1, Consent. Piano on Monday")[0], 0)

    def test_lines_around_a_table_and_streets_after_a_number(self):
        table = "| Name | Phone |\n|---|---|\n| Ben Lund | 07700 900124 |\n"
        self.assertEqual(self.found(f"# Committee\n\nChair: Margaret Okafor\n\n{table}", "Margaret Okafor", "a.md")[0], 1)
        self.assertEqual(self.found(f"Chair: Margaret Okafor\n\n{table}", "Ben Lund", "a.md")[0], 1)
        for name in ("a.txt", "a.md"):
            self.assertEqual(self.found("Margaret Okafor 07700 900123 12 High Street, Leeds\n", "at 12 High Street", name)[0], 1)

    def test_years_and_times_are_no_numbers(self):
        self.assertEqual(self.found("Name,Season,Time\nBen Lund,2026/27,10.30-11.30\n", "In 2026/27 we open 10.30-11.30")[0], 0)

    def test_what_stands_inside_marks_is_read_too(self):
        for name, written in {"a.html": '<a href="tel:07700900123">Ring</a>', "b.html": '<img alt="Margaret Okafor">', "c.html": "<!-- Margaret Okafor -->",
                              "a.md": "by <Margaret Okafor>", "b.md": "ages < 5, Margaret Okafor, ages > 5"}.items():
            with self.subTest(name):
                self.assertEqual(self.found(MEMBERS, written, public=name)[0], 1)

    def test_ordinary_words_and_other_columns_are_no_find(self):
        listed = "Our club\nName,Phone,Role,Town,Notes,Joined,Paid,Kind\nMargaret Green,07700 900123,Treasurer,Leeds,Tennis,03/05/2019,1200.00,Full Member\n" \
            "Will Hall,07700 900124,Chair,York,Paid late,04/05/2019,900.00,Full Member\n"
        code, shown = self.found(listed, "The Treasurer from Leeds plays Tennis. Paid: 1200.00 on 03/05/2019. Name, Phone, Address. A Full Member. Will you come to the Hall?")
        self.assertEqual(code, 0, shown)
        for column in (3, 4, 5, 6, 7, 8):
            self.assertIn(f"column {column} of a list", shown)
        self.assertEqual(self.found("Members\nMargaret Okafor\n", "Members only")[0], 0)
        self.assertEqual(self.found("Surname\nGreen\nOkafor\n", "Green grass")[0], 0)
        self.assertIn("look at", self.found("Surname\nGreen\nOkafor\n", "The Green family")[1])
        self.assertEqual(self.found("Name,Address\nBen Lund,\"12 High Street, Old Town, West Yorkshire\"\n", "The High Street in West Yorkshire")[0], 0)

    def test_what_is_not_compared_is_named(self):
        self.assertIn("long remarks", self.found("Name,About\nBen Lund," + "she said so " * 9 + "\n", "Hello")[1])
        self.assertIn("very short entries", self.found("Name\nAnn\nBen Lund\n", "Hello")[1])

    def test_a_fault_never_looks_like_all_is_well(self):
        (self.root / "members/a.json").write_text("[" * 100_000, encoding="utf-8")
        self.assertEqual(self.look("issue.md")[0], 2)
        (self.root / "members/a.json").unlink()
        (self.root / self.TEAM / "check_private.py").write_text(
            (self.root / self.TEAM / "check_private.py").read_text(encoding="utf-8").replace("    root = team.parent.parent\n", '    raise KeyError("Margaret Okafor")\n', 1), encoding="utf-8")
        code, shown = self.look("issue.md")
        self.assertEqual(code, 2)
        self.assertIn("KeyError", shown)
        self.assertNotIn("Okafor", shown)

    def test_other_places_in_office_files(self):
        for name, part, text in (
            ("a.docx", "word/diagrams/data1.xml", "<d xmlns:a='x'><a:p><a:t>Margaret Okafor</a:t></a:p></d>"), ("b.docx", "word/document.xml", '<d><docPr descr="Margaret Okafor"/></d>'),
            ("c.docx", "docProps/core.xml", "<d><creator>Margaret Okafor</creator></d>"), ("d.docx", "word/_rels/document.xml.rels", '<r Target="mailto:m.okafor@example.org"/>'),
            ("a.xlsx", "xl/workbook.xml", '<w><sheets><sheet name="Margaret Okafor" sheetId="1"/></sheets></w>'),
        ):
            with self.subTest(name):
                with zipfile.ZipFile(self.root / name, "w") as archive:
                    if part != "word/document.xml":
                        archive.writestr("word/document.xml", "<d><p>Hello</p></d>")
                    archive.writestr("xl/worksheets/sheet1.xml", "<s><headerFooter><oddHeader>x</oddHeader></headerFooter></s>")
                    archive.writestr(part, text)
                self.assertEqual(self.look(name)[0], 1)

    def test_two_letters_are_never_shown(self):
        shown = self.found(MEMBERS, "Margaret Okafor")[1]
        self.assertIn("M*** O***", shown)
        self.assertNotRegex(shown, "Ma|Ok")

    def test_word_headers_and_later_sheets_are_read(self):
        for old in (self.root / "members").iterdir():
            old.unlink()
        excel(self.root / "members/list.xlsx", [["Who", "Phone"], ["Someone Else", "0113 496 0000"]])
        space = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        with zipfile.ZipFile(self.root / "members/list.xlsx", "a") as archive:
            archive.writestr("xl/worksheets/sheet2.xml", f'<worksheet {space}><sheetData><row><c r="A1" t="inlineStr"><is><t>Margaret Okafor</t></is></c></row></sheetData></worksheet>')
        with zipfile.ZipFile(self.root / "issue.docx", "w") as archive:
            archive.writestr("word/document.xml", "<w:document xmlns:w='x'><w:p>Hello</w:p></w:document>")
            archive.writestr("word/header1.xml", "<w:hdr xmlns:w='x'><w:p><w:r><w:t>Marg</w:t></w:r><w:r><w:t>aret Okafor</w:t></w:r></w:p></w:hdr>")
        self.assertEqual(self.look("issue.docx")[0], 1)

    def test_the_lead_is_told_and_only_when_there_are_private_files(self):
        lead = (self.root / ".claude/skills/club-newsletter/SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f"python3 {self.TEAM}/check_private.py", lead)
        plain = build_team.render_team({**example("newsletter"), "private_files": []})
        self.assertNotIn(f"{self.TEAM}/check_private.py", plain)
        self.assertNotIn("check_private", plain[".claude/skills/club-newsletter/SKILL.md"])

    def test_places_outside_the_project_are_refused(self):
        for bad in ("../members", "/etc", "C:\\members", "a\\b", ""):
            with self.subTest(bad):
                problems, _ = build_team.check_plan({**self.plan, "private_files": [bad]})
                self.assertTrue(any("private_files" in problem for problem in problems))


class CheckUp(InAProject):
    TEAM = "team/agriculture-team"

    def setUp(self):
        super().setUp()
        build_team.build(example(), self.root, False)

    def check_up(self):
        before = {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()}
        shown = io.StringIO()
        with contextlib.redirect_stdout(shown):
            code = build_team.main(["checkup", str(self.root / self.TEAM)])
        self.assertEqual(before, {path: path.read_bytes() for path in self.root.rglob("*") if path.is_file()})
        return code, shown.getvalue()

    def test_a_new_team_has_done_nothing_yet(self):
        code, shown = self.check_up()
        self.assertEqual(code, 0)
        for words in ("The first job was never done", "DECISIONS.md is empty", "never mention the Record keeper", "Still open in FACTS.md: "):
            self.assertIn(words, shown)

    def test_a_team_that_works_gives_no_such_signs(self):
        self.write(f"{self.TEAM}/NOW.md", "# Now\n\nThe season planner, the record-keeper and the Cost and price watcher worked. The independent checker looked.\n\n## Waiting for the farmer\n\nNothing yet.\n")
        self.write(f"{self.TEAM}/DECISIONS.md", "# Decisions\n\n- 2027-01-04: sow late. The farmer. Wet ground.\n")
        self.write(f"{self.TEAM}/FACTS.md", "# Facts\n\n## Still to find out\n\nNothing yet.\n")
        code, shown = self.check_up()
        self.assertEqual(code, 0)
        self.assertIn("Nothing stands out", shown)

    def test_old_notes_changed_pages_and_a_changed_plan_are_named(self):
        long_ago = time.time() - 45 * 86400
        os.utime(self.root / self.TEAM / "NOW.md", (long_ago, long_ago))
        page = self.root / ".claude/agents/agriculture-team-record-keeper.md"
        page.write_text(page.read_text(encoding="utf-8") + "mine", encoding="utf-8")
        plan = self.root / self.TEAM / "team.json"
        plan.write_text(plan.read_text(encoding="utf-8").replace("never miss an important date", "miss nothing"), encoding="utf-8")
        shown = self.check_up()[1]
        self.assertIn("last changed 45 days ago", shown)
        self.assertIn("agriculture-team-record-keeper.md was changed by hand", shown)
        self.assertIn("The plan or the skill changed after the last build", shown)

    def test_points_that_say_nothing_or_are_done_do_not_count(self):
        self.write(f"{self.TEAM}/FACTS.md", "# Facts\n\n## Still to find out\n\n- Nothing yet.\n- None\n- [x] answered\n")
        self.write(f"{self.TEAM}/NOW.md", "# Now\n\n## Waiting for the farmer\n\n- Nothing yet.\n- Which field?\n")
        shown = self.check_up()[1]
        self.assertNotIn("Still open in FACTS.md", shown)
        self.assertIn("Waiting for the farmer: 1, such as: Which field?", shown)

    def test_long_notes_and_missing_headings_are_named(self):
        self.write(f"{self.TEAM}/NOW.md", "# Jetzt\n" + "\n- etwas" * 90)
        (self.root / self.TEAM / "DECISIONS.md").unlink()
        shown = self.check_up()[1]
        for words in ("One page is enough", 'NOW.md has no heading "Waiting for"', "DECISIONS.md is not there"):
            self.assertIn(words, shown)

    def test_a_folder_that_is_not_a_team_gives_a_plain_message(self):
        with contextlib.redirect_stdout(io.StringIO()) as shown, contextlib.redirect_stderr(shown):
            self.assertNotEqual(build_team.main(["checkup", str(self.root)]), 0)


class Tags(HTMLParser):
    EMPTY = {"meta", "br", "link", "img", "input"}

    def __init__(self):
        super().__init__()
        self.open, self.seen, self.links = [], [], []

    def handle_starttag(self, tag, attrs):
        self.seen.append(tag)
        self.links += [value for key, value in attrs if key in ("src", "href", "action")]
        if tag not in self.EMPTY:
            self.open.append(tag)

    def handle_endtag(self, tag):
        assert self.open.pop() == tag, tag


class PicturePage(InAProject):
    def page(self, plan):
        build_team.build(plan, self.root, False)
        return (self.root / f"team/{plan['name']}/START-HERE.html").read_text(encoding="utf-8")

    def test_everybody_is_in_the_picture_and_nothing_comes_from_the_internet(self):
        for name in ("agriculture", "newsletter", "software", "marketing"):
            with self.subTest(name):
                plan = example(name)
                text = self.page(plan)
                tags = Tags()
                tags.feed(text)
                self.assertEqual((tags.open, tags.links), ([], []))
                self.assertIn("default-src 'none'", text)
                for role in plan["roles"]:
                    self.assertIn(f"<h3>{role['title']}</h3>", text)

    def test_text_from_a_plan_is_never_markup(self):
        nasty = "<img src=x onerror=alert(1)></script><script>alert(2)</script> `<b>`"
        plan = changed(lambda p: (p.update(purpose=nasty, why_this_size=nasty, private=[nasty], originals=[nasty], owner_only=[nasty]), p["roles"][1].update(owns=[nasty])))
        tags = Tags()
        tags.feed(self.page(plan))
        self.assertNotIn("img", tags.seen)
        self.assertNotIn("b", tags.seen)
        self.assertEqual(tags.seen.count("script"), 1)

    def test_private_things_limits_and_buttons_are_on_the_page(self):
        plan = changed(lambda p: p.update(private=["Vet & bank letters"]))
        text = self.page(plan)
        for words in ("<li>Vet &amp; bank letters</li>", "Health, money and family matters", "not locks", 'role="status"', 'aria-label="Copy: /agriculture-team"',
                      "to change my team in team/agriculture-team/", ".start button:focus-visible{outline-color:var(--go-ink)", "details::details-content", "getElementById('said').textContent=t", "style-src 'unsafe-inline'; script-src 'unsafe-inline'\">"):
            self.assertIn(words, text)

    def test_files_that_were_there_before_are_listed_apart(self):
        self.write("AGENTS.md", "mine\n")
        plan = changed(lambda p: p.update(ai_tools=["claude", "codex"]))
        text = self.page(plan)
        if "AGENTS.md" in text:
            self.assertIn("AGENTS.md", text.split("These were here before")[1])

    def test_it_lists_the_same_pages_to_remove_as_the_text_page(self):
        text = self.page(example())
        plain = (self.root / "team/agriculture-team/START-HERE.md").read_text(encoding="utf-8")
        listed = set(re.findall(r"\.claude/[\w./-]+", plain.split("## For the AI")[0]))
        self.assertEqual(listed, set(re.findall(r"\.claude/[\w./-]+", text)))
        self.assertEqual(len(listed), 5)


if __name__ == "__main__":
    unittest.main()
