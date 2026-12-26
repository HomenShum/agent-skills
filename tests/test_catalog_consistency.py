import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text()
SKILLS = sorted(path.parent.name for path in (ROOT / "skills").glob("*/SKILL.md"))
LINK = r"\]\(skills/([a-z0-9-]+)/SKILL\.md\)"


def anchors(text):
    """GitHub-style heading anchors, ignoring fenced code."""
    text = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)
    return {
        re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        for heading in re.findall(r"^#+ (.+?)\s*$", text, re.M)
    }


class CatalogConsistency(unittest.TestCase):
    def test_every_directory_has_an_entrypoint(self):
        folders = sorted(p.name for p in (ROOT / "skills").iterdir() if p.is_dir() and not p.name.startswith("."))
        self.assertEqual(folders, SKILLS)

    def test_catalog_lists_each_skill_once_under_the_right_count(self):
        heading = f"## All {len(SKILLS)} skills\n"
        self.assertIn(heading, README)
        catalog = README.split(heading, 1)[1].split("\n## ", 1)[0]
        rows = [m[1] for line in catalog.splitlines() if line.startswith("|") and (m := re.search(LINK, line))]
        self.assertEqual(sorted(rows), SKILLS)
        for title, count, body in re.findall(r"^### (.+?) \((\d+)\)\n(.*?)(?=^### |\Z)", catalog, re.S | re.M):
            listed = [line for line in body.splitlines() if line.startswith("|") and re.search(LINK, line)]
            self.assertEqual(len(listed), int(count), title)

    def test_readme_links_no_unknown_skill(self):
        self.assertEqual(set(re.findall(LINK, README)), set(SKILLS))

    def test_stated_counts_match(self):
        seen = 0
        for path in [ROOT / "README.md", ROOT / "examples" / "hooks" / "README.md", *sorted((ROOT / "docs").glob("*.md"))]:
            text = path.read_text()
            stated = re.findall(
                r"(?:\b(?:each of the|all|the) |^- |^\*\*)(\d+) (?:skills\b(?! that)|independent workflows|written workflows|descriptions)",
                text, re.I | re.M)
            seen += len(stated)
            for count in stated:
                self.assertEqual(int(count), len(SKILLS), path.name)
        self.assertGreaterEqual(seen, 5)

    def test_readme_anchors_exist(self):
        for target, anchor in re.findall(r"\]\(([^\s)#]*)#([^\s)]+)\)", README):
            if ":" in target:
                continue
            text = (ROOT / target).read_text() if target else README
            self.assertIn(anchor, anchors(text), f"{target}#{anchor}")


if __name__ == "__main__":
    unittest.main()
