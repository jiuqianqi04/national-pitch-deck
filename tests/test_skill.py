"""Offline checks for the public skill. No WPS, network, or private library required."""

import contextlib
import io
import itertools
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / "skills/national-pitch-deck"
sys.path.insert(0, str(ROOT / "scripts"))
from check_deck import inspect_deck
import select_refs as refs


class RetrievalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.profile = refs.corpus()
        cls.tips = refs.annotated()
        cls.ids = {r["id"] for r in cls.rows}
        cls.topics = {r["topic"] for r in cls.rows}

    def test_public_corpus(self):
        self.assertEqual(len(self.ids), len(self.rows))
        self.assertEqual(len(self.ids), 674)
        self.assertEqual(sum(r["vote"] == "good" for r in self.rows), 498)
        self.assertEqual(sum(r["vote"] == "bad" for r in self.rows), 176)
        self.assertEqual(len(self.topics), 8)
        self.assertTrue(set(self.tips) <= self.ids)
        self.assertEqual(set(v["topic"] for v in self.tips.values()), self.topics)
        self.assertEqual(len(self.tips), 90)
        for row in self.rows:
            self.assertRegex(row["id"], r"^P[0-9]{4}$")
            self.assertEqual(len(row["fingerprints"]), 2)
            for page, signature in row["fingerprints"]:
                self.assertGreaterEqual(page, 1)
                self.assertRegex(signature, r"^[a-f0-9]{48}$")
            public = refs.disclose(row, None, self.tips)
            self.assertFalse({"pages", "preview", "fingerprints"} & public.keys())

    def test_routing(self):
        goals = "开场 技术 人物 场景 成果 数据 收尾".split()
        for topic, track, goal, seed in itertools.product(
            self.topics, ("路演", "教学"), goals, (0, 7, 27)
        ):
            with self.subTest(topic=topic, track=track, goal=goal, seed=seed):
                learn, avoid = refs.pick(self.rows, topic, track, goal, seed)
                self.assertEqual(len(learn), 3)
                self.assertIn(len(avoid), (1, 2))
                self.assertTrue(all(r["vote"] == "good" for r in learn))
                self.assertTrue(all(r["vote"] == "bad" for r in avoid))
                self.assertTrue(all(r["topic"] == topic for r in learn[:2]))
                used = {r["id"] for r in learn + avoid}
                self.assertEqual(len(used), len(learn) + len(avoid))
                if seed == 27:
                    more, other = refs.pick(self.rows, topic, track, goal, seed, used)
                    self.assertFalse(used & {r["id"] for r in more + other})

    def test_skip_never_inverts_votes(self):
        good = [r["id"] for r in self.rows if r["vote"] == "good"]
        picks, rejected = refs.pick(self.rows, "综合项目", skip=good)
        self.assertEqual(picks, [])
        self.assertTrue(rejected)
        self.assertEqual(refs.pick(self.rows, "综合项目", skip=self.ids), ([], []))

    def test_portable_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            page = Path(folder) / "compare.html"
            args = [
                "select_refs.py",
                "--portable",
                "--topic",
                "农业与生态",
                "--goal",
                "技术",
                "--brief",
                "指尖夹持果实，松开后复查接触处",
                "--seed",
                "7",
                "--board",
                str(page),
            ]
            results = io.StringIO()
            with (
                patch.object(sys, "argv", args),
                patch.object(refs, "library", side_effect=AssertionError),
                contextlib.redirect_stdout(results),
            ):
                self.assertEqual(refs.main(), 0)
            data = json.loads(results.getvalue())
            self.assertIn("触点", set().union(*(r["matched"] for r in data["learn"])))
            self.assertTrue(all(r["topic"] == "农业与生态" for r in data["avoid"]))
            markup = page.read_text(encoding="utf8")
            self.assertNotIn("file://", markup)
            self.assertNotIn("<img", markup)
            self.assertEqual(markup.count("<article>"), len(data["learn"] + data["avoid"]))
            with self.assertRaises(FileExistsError):
                refs.makeboard(data, page)

    def test_library_and_invalid_id(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            with self.assertRaises(ValueError):
                refs.library(base)
            (base / "screen").mkdir()
            (base / "learn").mkdir()
            (base / "learn/keymap.json").write_text('{"P0001":"../outside"}', encoding="utf8")
            with self.assertRaises(ValueError):
                refs.disclose(self.rows[0], base, self.tips)

    def test_document_examples(self):
        text = (ROOT / "references/selection.md").read_text(encoding="utf8")
        directions = {r["id"]: r["vote"] for r in self.rows}
        for line in text.splitlines():
            if not line.startswith("|P"):
                continue
            a, b = line.split("|")[1:3]
            for field, vote in [(a, "good"), (b, "bad")]:
                for key in field.split("、"):
                    self.assertIn(key, self.tips)
                    self.assertEqual(directions[key], vote)
        for md in ROOT.rglob("*.md"):
            for ref in re.findall(r"\]\(([^)]+)\)", md.read_text(encoding="utf8")):
                if "://" not in ref:
                    self.assertTrue((md.parent / ref).is_file(), ref)

    def test_public_manifest(self):
        for name in ("references/preferences.json", "references/decisions.json"):
            body = (ROOT / name).read_text(encoding="utf8")
            self.assertNotRegex(
                body,
                r"(?i)(?:https?://|file:///|[a-z]:[\\/]|[A-Z0-9._+-]+@[A-Z0-9.-]+\.|xy\d{5,}|ref-ln\d+|gh[a-f0-9]{13,})",
            )


class DeckTests(unittest.TestCase):
    def test_jump_must_reference_a_slide_in_the_show(self):
        rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        with tempfile.TemporaryDirectory() as temp:
            for page in (1, 9):
                path = Path(temp) / f"test-{page}.pptx"
                with ZipFile(path, "w") as z:
                    z.writestr(
                        "ppt/presentation.xml",
                        f'<pres xmlns:r="{rel}"><sldIdLst><sldId r:id="r1"/></sldIdLst></pres>',
                    )
                    z.writestr(
                        "ppt/_rels/presentation.xml.rels",
                        '<rels><r Id="r1" Target="slides/slide1.xml"/></rels>',
                    )
                    z.writestr(
                        "ppt/slides/slide1.xml",
                        f'<sld xmlns:r="{rel}"><t>文字</t><hlinkClick action="ppaction://hlinksldjump" r:id="nav"/></sld>',
                    )
                    z.writestr(
                        "ppt/slides/_rels/slide1.xml.rels",
                        f'<rels><r Id="nav" Target="slide{page}.xml" Type="{rel}/slide"/></rels>',
                    )
                report = inspect_deck(path)
                self.assertEqual(report["pages"][0]["links"], [1] if page == 1 else [])
                self.assertEqual(bool(report["review"]), page == 9)


if __name__ == "__main__":
    unittest.main()
