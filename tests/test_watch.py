import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".github" / "bot"))

import watch  # noqa: E402

GROUPS = ["group-1", "group-2"]


def spec(module="tree-help", idea="renters with broken heat get a signed repair letter",
         sources="https://example.org/a abcd-1234"):
    tools = "- LangChain Deep Agents: agent\n- Gemini: model\n- E2B: sandbox\n- AWS: hosting"
    body = "## What We Are Building\n%s\n## Sponsor Tools\n%s\n## Data Sources\n%s\n" % (idea, tools, sources)
    return watch.parse_spec("# Spec\n\nModule: %s\n\n%s" % (module, body))


def run(files, branch="group-1", author="student", approved=None, proposed=None, members=None, same_repo=True):
    return watch.guard(GROUPS, members or {}, ["boss"], author, same_repo, branch,
                       [("modified", f) for f in files], approved or {}, proposed)


class GuardTest(unittest.TestCase):
    def test_spec_alone_passes(self):
        self.assertEqual(run(["specs/group-1.md"], proposed=spec()), [])

    def test_blank_template_is_refused(self):
        blank = watch.parse_spec((ROOT / "specs" / "TEMPLATE.md").read_text())
        self.assertTrue(run(["specs/group-1.md"], proposed=blank))

    def test_two_sponsor_tools_are_enough(self):
        for text, passes in (("- E2B: sandbox\n- AWS: hosting", True), ("- AWS: hosting", False),
                             ("- E2B:\n- AWS: hosting", False), ("- Gemini: model\n- AWS: hosting", False)):
            partial = spec()
            partial["sections"]["sponsor tools"] = text
            errors = run(["specs/group-1.md"], proposed=partial)
            self.assertEqual(not errors, passes, text)
        filled = (ROOT / "specs" / "TEMPLATE.md").read_text().replace(":\n", ": used\n")
        found = run(["specs/group-1.md"], proposed=watch.parse_spec(filled))
        self.assertFalse([e for e in found if "Sponsor tools" in e])

    def test_spec_with_code_is_refused(self):
        self.assertTrue(run(["specs/group-1.md", "modules/tree-help/a.py"], proposed=spec()))

    def test_code_needs_an_approved_spec(self):
        self.assertTrue(run(["modules/tree-help/a.py"]))
        self.assertEqual(run(["modules/tree-help/a.py"], approved={"group-1": spec()}), [])

    def test_code_stays_in_its_folder(self):
        approved = {"group-1": spec()}
        for path in ("foundation/facts.py", ".github/workflows/x.yml", "specs/group-2.md",
                     "modules/tree-help-2/a.py", "modules/other/a.py"):
            self.assertTrue(run([path], approved=approved), path)

    def test_branch_author_and_fork(self):
        approved = {"group-1": spec()}
        files = ["modules/tree-help/a.py"]
        self.assertTrue(run(files, branch="my-branch", approved=approved))
        self.assertTrue(run(files, same_repo=False, approved=approved))
        self.assertTrue(run(files, approved=approved, members={"group-1": ["someone-else"]}))
        self.assertEqual(run(files, approved=approved, members={"group-1": ["Student"]}), [])

    def test_taken_or_reserved_names_and_deletion(self):
        taken = {"group-2": spec()}
        self.assertTrue(run(["specs/group-1.md"], proposed=spec(), approved=taken))
        self.assertTrue(run(["specs/group-1.md"], proposed=spec("tree-card")))
        self.assertTrue(run(["specs/group-1.md"], proposed=None))

    def test_cannot_take_an_existing_folder(self):
        taken = watch.guard(GROUPS, {}, [], "student", True, "group-1", [("added", "specs/group-1.md")],
                            {}, spec(), {"tree-help"})
        self.assertTrue(taken)
        own = watch.guard(GROUPS, {}, [], "student", True, "group-1", [("modified", "specs/group-1.md")],
                          {"group-1": spec()}, spec(), {"tree-help"})
        self.assertEqual(own, [])

    def test_duplicate_names_on_main_block_code(self):
        approved = {"group-1": spec(), "group-2": spec()}
        self.assertTrue(run(["modules/tree-help/a.py"], approved=approved))

    def test_maintainer_passes(self):
        self.assertEqual(run(["foundation/facts.py"], author="boss", branch="fix"), [])


class OverlapTest(unittest.TestCase):
    def test_similar_concepts_and_sources_are_flagged(self):
        found = watch.overlaps({"group-1 (approved)": spec("a-one"), "group-2 (approved)": spec("b-two")})
        self.assertEqual(len(found), 2)

    def test_different_specs_are_quiet(self):
        other = spec("b-two", "cyclists crossing bridges plan an accessible route",
                     "https://example.net/b wxyz-9876")
        self.assertEqual(watch.overlaps({"group-1 (approved)": spec("a-one"), "group-2 (approved)": other}), [])

    def test_sources_named_in_the_description_are_found(self):
        one = spec("a-one", "vendors pick a corner using abcd-1234 in real-time", "")
        two = spec("b-two", "cyclists plan routes in real-time from abcd-1234", "")
        found = watch.overlaps({"group-1 (approved)": one, "group-2 (approved)": two})
        shared = [f.split("data sources:")[1] for f in found if "data sources:" in f]
        self.assertEqual(shared, [" abcd-1234."])

    def test_comment_text_cannot_mention(self):
        self.assertNotIn("@", watch.safe("modules/@someone/x"))


if __name__ == "__main__":
    unittest.main()
