import importlib.util
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import engineering as e
import py_check
import routing as r


class Checks(unittest.TestCase):
    def test_parser(self):
        text = """Write `output/submission.zip` containing exactly three files:
### 1. `load.xlsx` sheet `Design`, columns `ID`, `Area`
**2. `report.md`**
| `plan.dxf` | title |
"""
        spec = e.infer(text)["files"]["output/submission.zip"]
        self.assertTrue(spec["exact"])
        self.assertEqual(len(spec["members"]), 3)
        self.assertEqual(
            spec["members"]["load.xlsx"]["sheets"]["Design"]["columns"], ["ID", "Area"]
        )

    def test_alternatives(self):
        spec = {
            "members": {"a.md": {}},
            "exact": True,
            "groups": {"specs/*.txt": 1},
            "one_of": [["b.md", "b.txt"]],
        }
        for extra in [False, True]:
            out = io.BytesIO()
            with zipfile.ZipFile(out, "w") as z:
                for n in ["a.md", "b.md", "specs/x.txt"] + (
                    ["b.txt", "stray.txt"] if extra else []
                ):
                    z.writestr(n, "ok")
            errors = []
            e.inspect_file("out.zip", out.getvalue(), spec, errors, [])
            self.assertEqual(len(errors), 2 if extra else 0)

    def test_snapshot_and_final(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            script = root / "solution.py"
            script.write_text("pass")
            spec = {"ifc": {"routing": True}, "argv": ["{ifc}"]}
            c = {"confirmed": True, "files": {str(script): spec}}
            receipt = root / (
                "ifc-" + e.script_digest(script.read_bytes(), spec) + ".json"
            )
            receipt.write_text(
                json.dumps(
                    {
                        "errors": [],
                        "warnings": [
                            "shared feed (0,0)",
                            "m.ifc 3 supports touch the runs they carry",
                        ],
                    }
                )
            )
            self.assertIn(
                e.audit(c, "save", root)["status"], ["saved", "saved_partial"]
            )
            script.write_text("pass # changed")
            self.assertEqual(e.audit(c, "final", root)["status"], "restored")
            self.assertEqual(script.read_text(), "pass")
            self.assertEqual(e.audit(c, "final", root)["status"], "partial")

    def test_drawing_mismatch(self):
        spec = {
            "inventory": {
                "services": ["water"],
                "feeds": {"water": [1, 2]},
                "row_count": 1,
                "notes": [{"name": "dimension", "sources": {"A": 10, "B": 12}}],
            },
            "networks": {"a": "water"},
        }
        errors = []
        e.check_inventory(None, spec, errors)
        self.assertEqual(len(errors), 3)

    def test_replay(self):
        self.assertEqual(
            py_check.body(b"A DATA;1 ENDSEC;"), py_check.body(b"B DATA;1 ENDSEC;")
        )
        self.assertNotEqual(
            py_check.body(b"A DATA;1 ENDSEC;"), py_check.body(b"A DATA;2 ENDSEC;")
        )

    @unittest.skipUnless(importlib.util.find_spec("ifcopenshell"), "optional IFC")
    def test_schema(self):
        import ifcopenshell

        f = ifcopenshell.file(schema="IFC4")
        errors = []
        e.check_inventory(f, {"validate_ifc": True}, errors)
        self.assertIn("missing IfcBuilding", errors)

    def test_folded(self):
        rows = [
            {"span": [10, 100], "across": y, "reach": 5, "minimum": 0.8}
            for y in (20, 60)
        ]
        args = {
            "rows": rows,
            "feed": (0, 90),
            "spines": [3],
            "levels": [0],
            "width": 2,
            "profiles": [
                {
                    "offsets": [-2, 2],
                    "entry_shift": -3,
                    "entry_reach": 3,
                    "return_x": 110,
                }
            ],
        }
        result = r.plan(**args)
        self.assertEqual(len(result["parts"]), 5)
        self.assertEqual(result["coverage"], [1, 1])
        self.assertEqual(result["parts"][0]["box"][4], 88)
        self.assertIsNone(
            r.plan(**{**args, "profiles": [{"entry_shift": 4, "entry_reach": 3}]})
        )

    def test_priority(self):
        args = {
            "rows": [{"span": [10, 110], "across": 20, "reach": 5, "minimum": 0.8}],
            "feed": (0, 20),
            "spines": [1],
            "levels": [0, 10],
            "width": 2,
        }
        result = r.coordinate(
            {"a": args}, review=lambda layout: [10 - layout["a"]["level"]]
        )
        self.assertEqual(result["services"]["a"]["level"], 10)

    def test_modular(self):
        import harness

        class S:
            workdir = "/tmp"

            def time_left(self):
                return 400

        for brief in (
            "Write memo.docx",
            "Write book.xlsx",
            "IFC4 routing",
            "Create output/submission.zip",
        ):
            s = S()
            s.instruction = brief
            guide = harness._guidance(s, "/tmp/example")
            self.assertEqual("routing.plan" in guide, "IFC" in brief)
            self.assertEqual("For calculation workbooks" in guide, "xlsx" in brief)
            self.assertEqual("ZIP DELIVERABLES" in harness.note(s), "zip" in brief)

    def test_inventory_freeze(self):
        spec = {
            "require_inventory": True,
            "inventory": {"source": "A"},
            "terminals": [{"role": "feed"}],
            "rows": [{"name": "r"}],
        }
        contract = {"files": {"model.py": {"ifc": spec}}}
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertTrue(e.source_errors(contract, root))
            e.freeze_inventory(contract, root)
            self.assertFalse(e.source_errors(contract, root))
            spec["rows"].clear()
            self.assertTrue(e.source_errors(contract, root))

    def test_profiles(self):
        profiles = r.corridor_profiles(
            [{"across": y, "reach": 5} for y in [0, 5, 50, 55]],
            3,
            entry_reach=2,
            returns=[70],
        )
        self.assertTrue(
            any(
                p.get("offsets") == [-3, 3] and p.get("return_x") == 70
                for p in profiles
            )
        )

    def test_stage2_hardenings(self):
        import harness

        self.assertEqual(harness.worker_stop_before_sec(3600), 390)
        self.assertEqual(harness.worker_stop_before_sec(None), 390)
        self.assertEqual(harness.worker_stop_before_sec(400), 90)
        self.assertGreater(harness.WORKER_RESERVE_SEC, harness.VERIFIER_MIN_SECONDS)

        spec = harness.unknown_model_spec("gemini-4-neon")
        self.assertNotIn("reasoning", spec)
        self.assertIn("image", spec["input"])

        class S:
            workdir = "/tmp"
            instruction = "Size LV cables in output/schedule.xlsx"
            def time_left(self):
                return 3600

        n = harness.note(S())
        self.assertIn(".context/_pages/", n)
        self.assertIn("about 53 minutes", n)

        h_src = Path(harness.__file__).read_text()
        self.assertNotIn("Unresolved final audit findings:", h_src)
        self.assertIn("harness: final audit:", h_src)

