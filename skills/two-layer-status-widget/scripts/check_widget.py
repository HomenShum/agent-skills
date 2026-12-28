#!/usr/bin/env python3
"""Check the structure of one two-layer status widget file. Standard library, no network.

Usage: check_widget.py FILE.html
Exit codes: 0 no structural defect, 1 defects listed, 2 bad invocation or unreadable file.
A clean result does not show that a swipe works, that the layout fits a phone, or that a number is true.
"""
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
LOADS = {"src", "srcset", "imagesrcset", "poster", "data", "background", "href", "xlink:href", "action", "formaction"}
PRIVATE = re.compile(r"/(?:Users|home)/[A-Za-z][^\s/\"'<]*|[A-Za-z]:\\Users\\|file://")
NETWORK = re.compile(r"\b(?:fetch|importScripts)\s*\(|\bimport\s*(?:\(|[\w{*'\"])|\b(?:XMLHttpRequest|WebSocket|EventSource|sendBeacon)\b")
UNSAFE = re.compile(r"\b(?:innerHTML|outerHTML|insertAdjacentHTML|srcdoc)\b|\bdocument\.write|\beval\s*\(|\bnew\s+Function\b")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.nodes, self.open, self.styles, self.scripts, self.text = [], [], "", "", ""

    def handle_starttag(self, tag, attrs):
        node = {"tag": tag, "attrs": {k: v or "" for k, v in attrs}, "text": "", "up": list(self.open)}
        self.nodes.append(node)
        if tag not in VOID:
            self.open.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.open.pop()

    def handle_endtag(self, tag):
        for index in range(len(self.open) - 1, -1, -1):
            if self.open[index]["tag"] == tag:
                del self.open[index:]
                return

    def handle_data(self, data):
        kind = self.open[-1]["tag"] if self.open else ""
        if kind == "style":
            self.styles += data
        elif kind == "script":
            self.scripts += data
        else:
            for node in self.open:
                node["text"] += data

    def having(self, name, value=None):
        return [n for n in self.nodes if name in n["attrs"] and value in (None, n["attrs"][name])]


def labelled(page, node):
    attrs = node["attrs"]
    if attrs.get("aria-label", "").strip():
        return True
    ids = attrs.get("aria-labelledby", "").split()
    return bool(ids) and all(any(n["attrs"].get("id") == i and n["text"].strip() for n in page.nodes) for i in ids)


def inside(node, parent):
    return any(up is parent for up in node["up"])


def addresses(name, value):
    """The addresses in one attribute. A srcset lists several, and a data: address holds commas itself."""
    if not name.endswith("srcset"):
        return [value.strip()]
    return re.findall(r"[\s,]*(\S*[^\s,])(?:,+(?=\s|$)|\s+[^,]*|$)", value)


PHASES = (
    ("antecedent", "Antecedent", "What happened & why"),
    ("action", "Action", "What was done"),
    ("advancement", "Advancement", "What changed & what's next"),
)


def normalized(text):
    return " ".join(text.split())


def check(source):
    page = Page()
    page.feed(source)
    page.close()
    found = []

    def need(ok, message):
        if not ok:
            found.append(message)

    tags = {n["tag"] for n in page.nodes}
    need(any(n["tag"] == "html" and n["attrs"].get("lang") for n in page.nodes), "html has no lang")
    need(any(n["attrs"].get("name") == "viewport" and "width=device-width" in n["attrs"].get("content", "") for n in page.nodes), "no mobile viewport")
    need(any(n["tag"] == "title" and n["text"].strip() for n in page.nodes), "no page title")
    need("main" in tags, "no main region")
    ids = [n["attrs"]["id"] for n in page.having("id")]
    need(len(ids) == len(set(ids)), "duplicate id")

    # Layer 1
    tiles = page.having("data-layer", "tile")
    need(len(tiles) == 1, "need exactly one data-layer=\"tile\"")
    if len(tiles) == 1:
        tile = tiles[0]
        need(tile["tag"] == "button", "the tile must be a button, so Enter and Space open it")
        need("aria-expanded" in tile["attrs"], "the tile has no aria-expanded")
        need(any(inside(n, tile) and n["text"].strip() for n in page.having("data-headline")), "the tile has no data-headline text")
        need(re.fullmatch(r"[1-9]\d*", tile["attrs"].get("data-stale-minutes", "")), "the tile has no positive data-stale-minutes")
        need(any(inside(n, tile) for n in page.having("data-age")), "the tile has no data-age slot for the freshness warning")
        times = [n["attrs"].get("datetime", "") for n in page.nodes if n["tag"] == "time" and inside(n, tile)]
        try:
            zoned = len(times) == 1 and datetime.fromisoformat(times[0].replace("Z", "+00:00")).tzinfo is not None
        except ValueError:
            zoned = False
        need(zoned, "the tile needs one <time datetime> with a full date, time and zone")

    # Layer 2
    decks = page.having("data-layer", "deck")
    need(len(decks) == 1, "need exactly one data-layer=\"deck\"")
    if len(decks) == 1:
        deck = decks[0]
        dialog = deck["tag"] == "dialog"
        need(dialog or deck["attrs"].get("role") == "dialog", "the deck is not a dialog")
        need(labelled(page, deck), "the deck has no accessible name")
        need("showModal" in page.scripts if dialog else "Escape" in page.scripts, "nothing opens the deck as a modal, or Escape is not handled")
        cards = [n for n in page.having("data-card") if inside(n, deck)]
        pips = [n for n in page.having("data-pip") if inside(n, deck)]
        need(len(cards) >= 2, "the deck needs at least two data-card sections")
        need(len(pips) == len(cards), f"{len(cards)} cards but {len(pips)} progress pips")
        for number, card in enumerate(cards, 1):
            need(labelled(page, card), f"card {number} has no accessible name")
            need(any(n["tag"] in {"h1", "h2", "h3"} and inside(n, card) and n["text"].strip() for n in page.nodes), f"card {number} has no heading")
            phases = [n for n in page.having("data-phase") if inside(n, card)]
            order = [n["attrs"]["data-phase"] for n in phases]
            expected = [p[0] for p in PHASES]
            need(bool(order) and len(order) % 3 == 0 and order == expected * (len(order) // 3),
                 f"card {number} must follow Antecedent → Action → Advancement")
            for index, phase in enumerate(phases):
                key = phase["attrs"]["data-phase"]
                spec = next((p for p in PHASES if p[0] == key), None)
                if spec is None:
                    continue
                _, heading, subtitle = spec
                where = f"card {number} {key}"
                need(not any(inside(phase, other) for other in phases if other is not phase), f"{where} is nested in another phase")
                headings = [n for n in page.nodes if n["tag"] == "h3" and inside(n, phase)]
                labels = [n for n in page.nodes if "phase-label" in n["attrs"].get("class", "").split() and inside(n, phase)]
                need(len(headings) == 1 and normalized(headings[0]["text"]) == heading, f"{where} needs the heading {heading}")
                need(len(labels) == 1 and normalized(labels[0]["text"]) == subtitle, f"{where} needs the subtitle {subtitle}")
                if len(headings) == 1 and len(labels) == 1:
                    h, label = headings[0], labels[0]
                    need(page.nodes.index(h) < page.nodes.index(label), f"{where} must put its heading before its subtitle")
                    content = normalized(phase["text"])
                    prefix = normalized(h["text"] + " " + label["text"])
                    need(content.startswith(prefix) and bool(content[len(prefix):].strip()), f"{where} needs content after its heading and subtitle")
        need(all(labelled(page, n) for n in pips), "a progress pip has no aria-label")
        # The template script writes to this slot on every card, so without it the deck never opens.
        need("data-count" not in page.scripts or any(inside(n, deck) for n in page.having("data-count")), "the script needs a data-count slot in the deck")
        for name in ("data-prev", "data-next", "data-close"):
            need(any(n["tag"] == "button" and inside(n, deck) and (n["text"].strip() or labelled(page, n)) for n in page.having(name)), f"the deck has no named {name} button")

    # Every phase belongs to a report card in the deck.
    for phase in page.having("data-phase"):
        need(any("data-card" in up["attrs"] and any(inside(up, deck) for deck in decks) for up in phase["up"]),
             "a data-phase section is outside a report card")

    # Interaction and fallbacks
    need(all(w in page.scripts for w in ("keydown", "ArrowLeft", "ArrowRight")), "no arrow-key navigation")
    need(all(w in page.scripts for w in ("touchstart", "touchend")) or all(w in page.scripts for w in ("pointerdown", "pointerup")), "no swipe handler")
    need("prefers-reduced-motion" in page.styles, "no reduced-motion rule")
    need("noscript" in tags, "no noscript fallback")

    # One file, no network, nothing private
    for node in page.nodes:
        for name, value in node["attrs"].items():
            local = all(not a or a.startswith(("#", "data:")) for a in addresses(name, value))
            if name in LOADS and not local and not (node["tag"] == "a" and name == "href"):
                found.append(f"<{node['tag']} {name}> loads another file or host")
            if re.match(r"\s*javascript:", value, re.I):
                found.append(f"<{node['tag']} {name}> runs a javascript: address")
    css = page.styles + " ".join(n["attrs"].get("style", "") for n in page.nodes)
    need("@import" not in css, "CSS @import")
    need(not re.search(r"url\(\s*['\"]?(?!['\"]?(?:data:|#))", css, re.I), "CSS url() loads another file or host")
    need(not NETWORK.search(page.scripts), "the script can reach the network")
    need(not UNSAFE.search(page.scripts), "the script inserts raw HTML or evaluates text")
    need(not PRIVATE.search(source), "a private file path is in the page")
    return found


def main(argv):
    if len(argv) != 2 or argv[1] in {"-h", "--help"}:
        print(__doc__.strip())
        return 0 if argv[1:] in (["-h"], ["--help"]) else 2
    try:
        source = Path(argv[1]).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        print(f"cannot read the file: {type(error).__name__}", file=sys.stderr)
        return 2
    found = check(source)
    for line in found:
        print(f"FAIL {line}")
    print(f"{len(found)} structural defects. Swipe, layout and the truth of each number still need a person.")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
