"""Cross-check the release independently of the task scores."""
import tempfile
import unittest
import zipfile
from pathlib import Path

from apau_transcription.__main__ import IDS, ROOT, MANIFEST, members, pack, read, verify


class Release(unittest.TestCase):
    def test_release_hashes_and_wave_formats(self):
        self.assertEqual(len(verify()), 156)

    def test_input_boundary(self):
        for tid in IDS:
            with self.subTest(task=tid):
                public = set(members(tid, "input"))
                self.assertTrue(public < set(members(tid, "evaluator")))
                self.assertTrue(all(n.startswith("input/") for n in public))
                base = ROOT / "tasks" / tid
                for name in public:
                    f = base / name
                    if f.suffix in (".json", ".md", ".py"):
                        text = f.read_text(encoding="utf8")
                        for term in ('"gold"', '"gt"', '"anchors"', 'private/', 'rubric.json', 'reference/'):
                            self.assertNotIn(term, text)

    def test_contracts(self):
        fields = segments = reviews = 0
        for tid in IDS:
            base = ROOT / "tasks" / tid
            r = read(base / "private/rubric.json")
            c = read(base / "input/answer_contract.json")
            self.assertEqual(c["sections"], {item["letter"]: item["title"] for item in r["rows"]})
            self.assertEqual(c["review_mode"], {item["letter"]: item["mode"] for item in r["rows"]})
            self.assertEqual(set(c["deliverables"]), {n.split("/")[-1] for n in members(tid, "evaluator")
                                                      if n.startswith("private/reference/")})
            reviews += len(r["rows"])
            if tid.startswith("E"):
                segments += len(r["rows"])
                for key in ["channels", "ticks", "tempo"]:
                    self.assertEqual(r[key], c[key])
                self.assertEqual(sum(row["baseline"] for row in r["rows"]),
                                 r["draft_n"] + r["gold_n"] - 2 * r["protected"])
            else:
                fs = [f for row in r["rows"] for f in row["fields"]]
                fields += len(fs)
                self.assertEqual(sum(f["points"] for f in fs), 70)
                self.assertEqual([f["key"] for f in fs], list(c["fields"]))
                for f in fs:
                    self.assertEqual(f["needs"], c["fields"][f["key"]]["requires"])
        self.assertEqual((fields, segments, reviews), (59, 20, 40))

    def test_selective_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            for audience in ["input", "evaluator"]:
                path = pack("U01", audience, read(MANIFEST), Path(tmp))
                with zipfile.ZipFile(path) as archive:
                    self.assertIn("input/mix.wav", archive.namelist())
                    self.assertEqual("private/reference/report.md" in archive.namelist(), audience == "evaluator")
                    self.assertNotIn("reviews.json", archive.namelist())

    def test_unknown_audience_rejected(self):
        with self.assertRaises(ValueError):
            members("U01", "all")
