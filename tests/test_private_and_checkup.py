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
                self.assertIn("members/list.csv", shown)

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
        self.assertEqual(code, 0)
        self.assertIn("note     members/notes.txt is running text", shown)
        self.assertIn("no names", shown)

    def test_word_and_excel_files_and_plain_lists(self):
        excel(self.root / "members/more.xlsx", [["Name", "Kind"], ["Petra Lindqvist", "adult"], ["Olu Adeyemi", "adult"]])
        self.write("members/short.txt", "Grace Whitlock\n- Ivan Petrov\n")
        with zipfile.ZipFile(self.root / "issue.docx", "w") as archive:
            archive.writestr("word/document.xml", "<w:p><w:r><w:t>Thanks to Petra Lind</w:t></w:r><w:r><w:t>qvist &amp; Ivan Petrov</w:t></w:r></w:p>")
        code, shown = self.look("issue.docx")
        self.assertEqual((code, shown.count("PRIVATE  issue.docx")), (1, 2), shown)
        excel(self.root / "out.xlsx", [["Who"], ["Grace Whitlock"]])
        self.assertEqual(self.look("out.xlsx")[0], 1)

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
        for words in ("The first job was never done", "DECISIONS.md is empty", "never mention the Record keeper", "are still open"):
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
        self.assertIn("The plan changed after the last build", shown)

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

    def test_it_lists_the_same_pages_to_remove_as_the_text_page(self):
        text = self.page(example())
        plain = (self.root / "team/agriculture-team/START-HERE.md").read_text(encoding="utf-8")
        listed = set(re.findall(r"\.claude/[\w./-]+", plain.split("## For the AI")[0]))
        self.assertEqual(listed, set(re.findall(r"\.claude/[\w./-]+", text)))
        self.assertEqual(len(listed), 5)


if __name__ == "__main__":
    unittest.main()
