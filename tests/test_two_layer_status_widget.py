"""Checks the widget checker: the shipped template passes, and each defect is named.

Does not prove: that a swipe works, that the layout fits a phone, or that a number is true.
"""
import importlib.util
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "skills/two-layer-status-widget"
SCRIPT = SKILL / "scripts/check_widget.py"
TEMPLATE = (SKILL / "references/widget-template.html").read_text(encoding="utf-8")
spec = importlib.util.spec_from_file_location("check_widget", SCRIPT)
widget = importlib.util.module_from_spec(spec)
spec.loader.exec_module(widget)

HEAD = "</head>"
SCRIPT_END = "</script>"
# (name, text to replace, replacement, words expected in the finding)
DEFECTS = [
    ("no tile", 'data-layer="tile"', "", 'one data-layer="tile"'),
    ("tile is not a button", '<button class="tile" type="button"', '<div class="tile"', "must be a button"),
    ("no headline", "data-headline", "", "data-headline"),
    ("no expansion state", 'aria-expanded="false"', "", "aria-expanded"),
    ("time without a zone", "2026-01-15T09:40:00Z", "2026-01-15T09:40:00", "date, time and zone"),
    ("not a time", "2026-01-15T09:40:00Z", "yesterday", "date, time and zone"),
    ("no stale threshold", 'data-stale-minutes="60"', "", "data-stale-minutes"),
    ("no age slot", "<span data-age></span>", "", "data-age"),
    ("no deck", 'data-layer="deck"', "", 'one data-layer="deck"'),
    ("deck has no name", 'aria-label="Release checks report"', "", "deck has no accessible name"),
    ("deck is never opened", "deck.showModal();", "", "opens the deck"),
    ("card without a pip", '<button type="button" data-pip aria-label="Card 4: Decision"></button>', "", "4 cards but 3"),
    ("pip has no name", 'aria-label="Card 2: Evidence"', "", "pip has no aria-label"),
    ("card points at a missing title", 'aria-labelledby="evidence-title"', 'aria-labelledby="gone"', "card 2 has no accessible name"),
    ("duplicate id", 'id="evidence"', 'id="outcome"', "duplicate id"),
    ("no card count slot", '<span data-count role="status"></span>', "", "data-count"),
    ("no close button", "data-close>", ">", "data-close"),
    ("no previous button", "data-prev>", ">", "data-prev"),
    ("no arrow keys", "ArrowLeft", "KeyQ", "arrow-key"),
    ("no swipe", "touchend", "click", "swipe"),
    ("no reduced motion", "prefers-reduced-motion", "min-width", "reduced-motion"),
    ("no fallback", "noscript", "template", "noscript"),
    ("no viewport", 'name="viewport"', 'name="other"', "viewport"),
    ("no language", 'lang="en"', "", "lang"),
    ("remote script", HEAD, '<script src="https://cdn.example/x.js"></script></head>', "<script src>"),
    ("remote stylesheet", HEAD, '<link rel="stylesheet" href="//cdn.example/x.css"></head>', "<link href>"),
    ("second local file", HEAD, '<script src="app.js"></script></head>', "<script src>"),
    ("remote image", "</main>", '<img alt="x" src="https://img.example/x.png"></main>', "<img src>"),
    ("remote srcset", "</main>", '<img alt="x" srcset="https://img.example/x.png 2x"></main>', "<img srcset>"),
    ("inline then remote srcset", "</main>", '<img alt="x" srcset="data:image/gif;base64,R0lGOD= 1x, https://img.example/x.png 2x"></main>', "<img srcset>"),
    ("mixed srcset without spaces", "</main>", '<img alt="x" srcset="data:image/gif;base64,R0lGOD= 1x,//img.example/x.png 2x"></main>', "<img srcset>"),
    ("mixed srcset without descriptors", "</main>", '<img alt="x" srcset="data:image/gif;base64,R0lGOD=, x.png"></main>', "<img srcset>"),
    ("mixed srcset on a source", "</main>", '<picture><source srcset="data:image/gif;base64,R0lGOD= 100w,\n https://img.example/x.png 200w"></picture></main>', "<source srcset>"),
    ("remote font", "</style>", "@font-face { src: url('https://fonts.example/a.woff2') }</style>", "url()"),
    ("css import", "</style>", "@import 'x.css';</style>", "@import"),
    ("network call", SCRIPT_END, "fetch('/x')</script>", "network"),
    ("module import", SCRIPT_END, "import x from 'y'</script>", "network"),
    ("raw html", SCRIPT_END, "document.body.innerHTML = name</script>", "raw HTML"),
    ("javascript address", "</main>", '<a href="javascript:x()">x</a></main>', "javascript:"),
    ("private path", "</main>", "<p>/" + "Users" + "/example/report</p></main>", "private file path"),
]


class CheckWidget(unittest.TestCase):
    def test_template_passes(self):
        self.assertEqual(widget.check(TEMPLATE), [])

    def test_each_defect_is_named(self):
        for name, old, new, words in DEFECTS:
            with self.subTest(name):
                self.assertIn(old, TEMPLATE)
                self.assertIn(words, "\n".join(widget.check(TEMPLATE.replace(old, new))))

    def test_evidence_link_and_inline_image_are_allowed(self):
        page = TEMPLATE.replace("</main>", '<a href="https://example.com/run">run</a><img alt="" src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" srcset="data:image/gif;base64,R0lGOD= 1x, data:image/gif;base64,//R0lGOD= 2x"></main>')
        self.assertEqual(widget.check(page), [])

    def first_card_phases(self):
        card = re.search(r'<section class="card".*?</section>', TEMPLATE, re.S).group(0)
        phases = re.findall(r'<div class="phase" data-phase="[^"]+">.*?</div>', card, re.S)
        self.assertEqual(len(phases), 3)
        return card, phases

    def test_every_template_card_has_the_causal_sequence(self):
        page = widget.Page()
        page.feed(TEMPLATE)
        page.close()
        cards = page.having("data-card")
        self.assertEqual(len(cards), 4)
        for card in cards:
            phases = [n for n in page.having("data-phase") if widget.inside(n, card)]
            self.assertEqual([n["attrs"]["data-phase"] for n in phases], ["antecedent", "action", "advancement"])
        self.assertEqual(widget.check(TEMPLATE), [])

    def test_missing_or_duplicate_phase_is_rejected(self):
        card, phases = self.first_card_phases()
        for phase in phases:
            with self.subTest(phase=phase[:60]):
                for replacement in ("", phase + phase):
                    changed = card.replace(phase, replacement, 1)
                    found = widget.check(TEMPLATE.replace(card, changed, 1))
                    self.assertIn("card 1 must follow Antecedent → Action → Advancement", found)

    def test_reordered_phases_are_rejected(self):
        card, phases = self.first_card_phases()
        changed = card.replace(phases[0], "PLACEHOLDER", 1).replace(phases[1], phases[0], 1).replace("PLACEHOLDER", phases[1], 1)
        self.assertIn("card 1 must follow Antecedent → Action → Advancement",
                      widget.check(TEMPLATE.replace(card, changed, 1)))

    def test_phase_heading_subtitle_and_content_are_required(self):
        card, phases = self.first_card_phases()
        first = phases[0]
        cases = [
            (first.replace("<h3>Antecedent</h3>", "<h3>Background</h3>"), "card 1 antecedent needs the heading Antecedent"),
            (first.replace("What happened &amp; why", "Details"), "card 1 antecedent needs the subtitle What happened & why"),
            (re.sub(r'(<p class="phase-label">.*?</p>).*(</div>)', r'\1\2', first, flags=re.S), "card 1 antecedent needs content after its heading and subtitle"),
            (first.replace('data-phase="antecedent"', 'data-phase="unknown"'), "card 1 must follow Antecedent → Action → Advancement"),
        ]
        for changed, message in cases:
            with self.subTest(message=message):
                found = widget.check(TEMPLATE.replace(card, card.replace(first, changed, 1), 1))
                self.assertIn(message, found)

    def test_separate_lanes_can_repeat_the_complete_sequence(self):
        card, phases = self.first_card_phases()
        changed = card.replace("</section>", "".join(phases) + "</section>")
        self.assertEqual(widget.check(TEMPLATE.replace(card, changed, 1)), [])

    def test_phase_outside_a_card_is_rejected(self):
        _, phases = self.first_card_phases()
        found = widget.check(TEMPLATE.replace("</main>", phases[0] + "</main>"))
        self.assertIn("a data-phase section is outside a report card", found)

    def test_documented_schema_matches_the_checker(self):
        schema = (SKILL / "references/card-schema.md").read_text(encoding="utf-8")
        example = json.loads(re.search(r"```json\n(.*?)\n```", schema, re.S).group(1))
        self.assertEqual([k for k in example if k != "title"], [p[0] for p in widget.PHASES])
        for key, heading, subtitle in widget.PHASES:
            self.assertTrue(example[key].strip())
            self.assertIn(f"| `{key}` | {heading} | {subtitle} |", schema)

    def test_exit_codes(self):
        def run(*args):
            return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True).returncode
        with tempfile.TemporaryDirectory() as tmp:
            broken = Path(tmp) / "broken.html"
            broken.write_text("<html><body><p>Not a widget</body>")
            self.assertEqual(run(str(SKILL / "references/widget-template.html")), 0)
            self.assertEqual(run(str(broken)), 1)
            self.assertEqual(run(str(Path(tmp) / "missing.html")), 2)
            self.assertEqual(run(), 2)


if __name__ == "__main__":
    unittest.main()
