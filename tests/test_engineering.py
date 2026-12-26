import asyncio
import contextlib
import importlib.util
import io
import json
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

import engineering as e
import py_check


class Tests(unittest.TestCase):
    def inspect(self, name, data, spec):
        errors, warnings = [], []
        e.inspect_file(name, data, spec, errors, warnings)
        return errors, warnings

    def test_seed(self):
        text = """Write `/work/output/package.zip`. Produce `output/package.zip` for P in {X, Y}:
1. `plant_P.xlsx`
2. `plant_P.dxf`
3. `basis.md`
| `Load` | at least 40 rows |
"""
        c = e.infer(text)
        self.assertEqual(len(c["files"]), 1)
        m = next(iter(c["files"].values()))["members"]
        self.assertEqual(len(m), 5)
        self.assertEqual(m["plant_Y.xlsx"]["sheets"]["Load"]["min_rows"], 40)
        self.assertTrue(c["requirements"])
        self.assertFalse(c["confirmed"])

    def test_solver(self):
        self.assertEqual(
            e.best_feasible([4, 1, 3], lambda x: {"margin": x - 2}, lambda x: x)[1], 3
        )
        self.assertIsNone(
            e.best_feasible([1], lambda x: {"margin": float("nan")}, lambda x: x)
        )
        self.assertIsNone(e.best_feasible([1], lambda x: {"margin": -1}, lambda x: x))
        self.assertEqual(
            e.best_feasible([1, 2], lambda x: {"ok": 1}, lambda x: x, maximize=True)[0],
            2,
        )

    def test_route(self):
        b = [0, 0, 0, 20, 20, 0]
        wall = [[4, 0, -1, 6, 6, 1]]
        path = e.route([0, 0, 0], [20, 0, 0], wall, b, 10, 1)
        self.assertEqual(len(path), 5)
        self.assertEqual(path[1], (0, 10, 0))
        self.assertIsNone(e.route([0, 0, 0], [20, 0, 0], wall, b, 10, 5))
        self.assertIsNone(e.route([0, 0, 0], [20, 0, 0], wall, b, 10, 1, max_nodes=1))

    def test_geometry(self):
        boxes = {
            "a": [0, 0, 0, 10, 10, 10],
            "b": [8, 0, 0, 20, 10, 10],
            "c": [24, 0, 0, 30, 10, 10],
        }
        pairs, groups = e.geometry(boxes, dict.fromkeys(boxes, "feed"), tolerance=2)
        self.assertFalse(pairs)
        self.assertEqual(groups, [("feed", 2)])
        self.assertEqual(len(e.geometry(boxes, gap=5, allowed=[["a", "b"]])[0]), 1)
        self.assertEqual(len(e.geometry(boxes, tolerance=1)[0]), 1)
        with self.assertRaises(ValueError):
            e.geometry({"x": [1, 1, 1, 0, 0, 0]})

    def test_archive(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("a.csv", "A,B\n1,2")
        errors, _ = self.inspect(
            "a.zip",
            buf.getvalue(),
            {"members": {"a.csv": {"min_rows": 2}, "b.csv": {}}},
        )
        self.assertEqual(len(errors), 2)
        with zipfile.ZipFile(buf := io.BytesIO(), "w") as z:
            z.writestr("../bad", "x")
        with self.assertRaises(ValueError):
            self.inspect("a.zip", buf.getvalue(), {})

    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            f = root / "report.json"
            f.write_text('{"valid":true}')
            c = {"files": {str(f): {}}}
            self.assertEqual(e.audit(c, "save", root)["status"], "partial")
            c["confirmed"] = True
            self.assertEqual(e.audit(c, "save", root)["status"], "saved")
            f.write_text("bad")
            self.assertEqual(
                e.audit(dict(c, changed=True), "final", root)["status"], "errors"
            )
            self.assertEqual(e.audit(c, "final", root)["status"], "restored")
            self.assertTrue(json.loads(f.read_text())["valid"])

    def test_script(self):
        c = e.infer(
            "One self-contained Python script at `output/a.py` writes one IFC4 file to sys.argv[1]. Run headless in 300 s."
        )
        self.assertEqual(c["files"]["output/a.py"]["seconds"], 300)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "a.py"
            f.write_text(
                "from pathlib import Path; import sys; Path(sys.argv[1]).touch()"
            )
            out = Path(d) / "marker"
            spec = {"seconds": 1}
            c = {"files": {str(f): spec}}
            py_check.check(c, 2)
            self.assertFalse(out.exists())
            spec["argv"] = [str(out)]
            with contextlib.redirect_stdout(io.StringIO()):
                py_check.check(c, 0)
                self.assertFalse(out.exists())
                py_check.check(c, 3)
            self.assertTrue(out.exists())

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "optional openpyxl")
    def test_excel(self):
        import openpyxl

        wb = openpyxl.Workbook()
        wb.active.append(["Hours", "Cost"])
        wb.active.append([10, "=A2*2"])
        buf = io.BytesIO()
        wb.save(buf)
        rule = {"numeric": ["Hours"], "formulas": ["Cost"], "sums": {"Hours": 10}}
        spec = {"sheets": {"Sheet": rule}}
        self.assertEqual(self.inspect("a.xlsx", buf.getvalue(), spec), ([], []))
        rule.update(min_rows=40, columns=["Missing"], sums={"Hours": 9})
        self.assertEqual(len(self.inspect("a.xlsx", buf.getvalue(), spec)[0]), 3)

    @unittest.skipUnless(importlib.util.find_spec("ezdxf"), "optional ezdxf")
    def test_dxf(self):
        import ezdxf

        doc = ezdxf.new()
        doc.modelspace().add_line((0, 0), (1, 1), dxfattribs={"layer": "Flow"})
        buf = io.StringIO()
        doc.write(buf)
        self.assertEqual(
            self.inspect("a.dxf", buf.getvalue().encode(), {"layers": ["Flow"]}),
            ([], []),
        )
        self.assertTrue(
            self.inspect("a.dxf", buf.getvalue().encode(), {"layers": ["B"]})[0]
        )

    @unittest.skipUnless(
        importlib.util.find_spec("ifcopenshell"), "optional ifcopenshell"
    )
    def test_ifc_world(self):
        import numpy as np
        from ifcopenshell import api

        model = api.run("project.create_file", version="IFC4")
        api.run("root.create_entity", model, ifc_class="IfcProject")
        api.run("unit.assign_unit", model)
        ctx = api.run("context.add_context", model, context_type="Model")
        body = api.run(
            "context.add_context",
            model,
            context_type="Model",
            context_identifier="Body",
            target_view="MODEL_VIEW",
            parent=ctx,
        )
        for offset in (2, 2.9):
            wall = api.run(
                "root.create_entity",
                model,
                ifc_class="IfcCableCarrierSegment"
                if offset == 2
                else "IfcBuildingElementProxy",
            )
            rep = api.run(
                "geometry.add_wall_representation",
                model,
                context=body,
                length=1,
                height=2,
                thickness=0.2,
            )
            api.run(
                "geometry.assign_representation",
                model,
                product=wall,
                representation=rep,
            )
            mat = np.eye(4)
            mat[0, 3] = offset
            if offset > 2:
                mat[1:3, 3] = [0.05, 0.1]
            api.run("geometry.edit_object_placement", model, product=wall, matrix=mat)
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "walls.ifc"
            model.write(str(f))
            boxes, skipped = e.ifc_boxes(f)
            self.assertTrue(any("collision" in hit for hit in e.mesh_pairs(model, 2)))
            self.assertFalse(skipped)
            self.assertAlmostEqual(min(b[0] for b in boxes.values()), 2000)
            self.assertAlmostEqual(e.geometry(boxes)[0][0][2], 100)
            self.assertIn(
                "AABB", self.inspect("a.ifc", f.read_bytes(), {"routing": True})[1][0]
            )

        for x, finding in [
            (2.9, "solid box intrusions"),
            (3.0, "flush contacts"),
        ]:
            mat[:3, 3] = [x, 0, 0]
            api.run("geometry.edit_object_placement", model, product=wall, matrix=mat)
            errors, warnings = self.inspect(
                "route.ifc", model.to_string().encode(), {"routing": True}
            )
            self.assertTrue(
                any(finding in item for item in errors),
                (errors, warnings),
            )
        # the contact is an error, unless it is intended or 1 mm stays free
        flush = lambda **spec: any(
            "flush contacts" in item
            for item in self.inspect(
                "route.ifc", model.to_string().encode(), dict(spec, routing=True)
            )[0]
        )
        pair = [p.GlobalId for p in model.by_type("IfcElement")]
        self.assertTrue(flush())
        self.assertFalse(flush(joint_gap=0))
        self.assertFalse(flush(allowed=[pair]))
        for label, expected in (("SUP-BW-01", False), ("Hanger 3", False), ("Supply tap", True)):
            wall.Name = label
            self.assertEqual(flush(), expected, label)
        mat[0, 3] = 3.001
        api.run("geometry.edit_object_placement", model, product=wall, matrix=mat)
        self.assertFalse(flush())

    def test_pipe_contact_and_intrusion(self):
        pipes = {
            "a": ((0, -10, 0), (0, 10, 0), 2, 1),
            "b": ((2, 0, 0), (15, 0, 0), 1, 0),
        }
        services = dict.fromkeys(pipes, "water")
        self.assertEqual(e.pipe_joints(pipes, services), ([], {("a", "b")}))
        pipes["b"] = ((1.2, 0, 0), (15, 0, 0), 1, 0)
        self.assertEqual(e.pipe_joints(pipes, services, 2), ([("a", "b", 0.8)], set()))
        self.assertTrue(e.pipe_joints(pipes, {})[0])
        pipes["b"] = ((2.3, 0, 0), (15, 0, 0), 1, 0)
        self.assertFalse(e.pipe_joints(pipes, services)[1])
        self.assertTrue(e.pipe_joints(pipes, services, 0.4)[1])
        self.assertFalse(e.pipe_joints(pipes, {"a": "cold", "b": "hot"}, 0.4)[1])

    def test_parallel_and_skew(self):
        a = ((1, 0, 0), (0, 0, 0), 0.5, 0)
        self.assertIsNone(e.pipe_gap(a, ((0, 2, 0), (1, 2, 0), 0.5, 0)))
        self.assertEqual(e.pipe_gap(a, ((1, 0, 0), (2, 0, 0), 0.5, 0)), 0)
        self.assertAlmostEqual(e.pipe_gap(a, ((0.95, 0, 0), (2, 0, 0), 0.5, 0)), -0.05)
        self.assertGreater(e.pipe_gap(a, ((0.5, 1, 1.5), (0.5, -1, 1.5), 0.5, 1)), 0)

    def test_box_gap_independent(self):
        boxes = {"a": [0, 0, 0, 1, 1, 1], "b": [1.25, 0, 0, 2, 1, 1]}
        n = dict.fromkeys(boxes, "n")
        self.assertTrue(e.geometry(boxes, n, tolerance=2)[1])
        self.assertFalse(e.geometry(boxes, n, joint_gap=0.3)[1])

    def test_ifc_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            script = root / "run.py"
            script.write_text("pass")
            spec = {"ifc": {"routing": True}, "argv": ["{ifc}"]}
            c = {"files": {str(script): spec}, "confirmed": True}
            self.assertEqual(e.audit(c, "final", root)["status"], "partial")
            f = root / ("ifc-" + e.script_digest(script.read_bytes(), spec) + ".json")
            f.write_text(json.dumps({"errors": ["intrusion"], "warnings": []}))
            self.assertEqual(e.audit(c, "final", root)["status"], "errors")
            spec["ifc"]["joint_gap"] = 2
            self.assertEqual(e.audit(c, "final", root)["status"], "partial")
            del spec["ifc"]["joint_gap"]
            script.write_text("pass\n")
            self.assertEqual(e.audit(c, "final", root)["status"], "partial")

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "optional openpyxl")
    def test_independent_balances(self):
        import openpyxl

        b = openpyxl.Workbook()
        b.active.title = "Inputs"
        b.active.append(["duration", "rate", "other"])
        b.active.append([10, 5, 1])
        b.active.append([20, 2, 2])
        t = b.create_sheet("Summary")
        t.append([90, 90.1, 1000, 995, 5, "=C1-D1"])
        blob = io.BytesIO()
        b.save(blob)

        def run(rule):
            return self.inspect("example.xlsx", blob.getvalue(), {"checks": [rule]})

        rule = dict(
            table="Inputs",
            terms=[[1, "duration", "rate"]],
            reported="Summary!A1",
            max="Summary!B1",
        )
        errors, warnings = run(rule)
        self.assertFalse(errors)
        self.assertIn("near limit", warnings[0])
        self.assertIn("margin -1", run(dict(rule, max=89))[0][0])
        self.assertTrue(run(dict(rule, terms=[[1, "rate"]]))[0])
        self.assertTrue(run(dict(rule, reported="Summary!F1"))[1])
        self.assertTrue(run(dict(rule, terms=[[1, "missing"]]))[1])
        self.assertFalse(run(dict(rule, max=120))[1])
        self.assertTrue(run(dict(rule, max=120, uncertainty=40))[1])
        diff = dict(
            terms=[[1, "Summary!C1"], [-1, "Summary!D1"]], reported="Summary!E1", min=4
        )
        self.assertEqual(run(diff), ([], []))
        self.assertIn("sensitive", run(dict(diff, stress_fraction=0.001))[1][0])
        self.assertTrue(run(dict(diff, min=6))[0])
        self.assertTrue(run(dict(diff, terms=[[1, "Summary!E1"]]))[1])
        self.assertEqual(
            run(
                dict(
                    table="Inputs",
                    terms=[[1, "rate"]],
                    reduce="max",
                    reported="Summary!E1",
                )
            ),
            ([], []),
        )

    @unittest.skipUnless(
        importlib.util.find_spec("ifcopenshell"), "optional ifcopenshell"
    )
    def test_ifc_pipe_export(self):
        import ifcopenshell.api as api
        import numpy as np

        model = api.run("project.create_file", version="IFC4")
        api.run("root.create_entity", model, ifc_class="IfcProject")
        api.run("unit.assign_unit", model)
        ctx = api.run("context.add_context", model, context_type="Model")
        body = api.run(
            "context.add_context",
            model,
            context_type="Model",
            context_identifier="Body",
            target_view="MODEL_VIEW",
            parent=ctx,
        )
        networks = {}
        for i in [0, 1]:
            obj = api.run("root.create_entity", model, ifc_class="IfcPipeSegment")
            networks[obj.GlobalId] = "supply"
            profile = model.createIfcCircleProfileDef("AREA", None, None, 50.0)
            rep = api.run(
                "geometry.add_profile_representation",
                model,
                context=body,
                profile=profile,
                depth=2.0,
            )
            api.run(
                "geometry.assign_representation", model, product=obj, representation=rep
            )
            mat = np.eye(4)
            if i:
                mat[:3, :3] = [[0, 0, 1], [1, 0, 0], [0, 1, 0]]
                mat[:3, 3] = [0.0492, 0, 1]
            api.run("geometry.edit_object_placement", model, product=obj, matrix=mat)
        spec = {
            "routing": True,
            "networks": networks,
            "tolerance": 2,
            "allowed": [list(networks)],
            "outer_diameter_mm": dict.fromkeys(networks, 100),
            "terminals": [
                {
                    "service": "supply",
                    "role": "feed",
                    "point": [0, 0, 0],
                    "reach": 1,
                    "source": "drawing",
                }
            ],
        }

        def verify():
            return self.inspect("test.ifc", model.to_string().encode(), spec)

        self.assertTrue(any("0.8" in err for err in verify()[0]))
        self.assertTrue(any("collision" in err for err in verify()[0]))
        mat[0, 3] = 0.05
        api.run("geometry.edit_object_placement", model, product=obj, matrix=mat)
        self.assertEqual(verify(), ([], []))
        # exactly flush is reported unless the contact is listed as intended
        allowed = spec.pop("allowed")
        errors, _ = verify()
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("1 flush contacts", errors[0])
        # 1 mm apart is clean and still connected
        mat[0, 3] = 0.051
        api.run("geometry.edit_object_placement", model, product=obj, matrix=mat)
        self.assertEqual(verify()[0], [])
        mat[0, 3] = 0.05
        api.run("geometry.edit_object_placement", model, product=obj, matrix=mat)
        spec["allowed"] = allowed
        spec["outer_diameter_mm"] = dict.fromkeys(networks, 120)
        self.assertTrue(any("intrusions" in err for err in verify()[0]))
        spec["outer_diameter_mm"] = dict.fromkeys(networks, 100)
        trunk = model.by_guid(next(iter(networks)))
        properties = api.run("pset.add_pset", model, product=trunk, name="Pset_Pipe")
        api.run(
            "pset.edit_pset",
            model,
            pset=properties,
            properties={
                "BareOD_mm": 100.0,
                "InsulationThickness_mm": 10.0,
                "InsulatedOD_mm": 120.0,
            },
        )
        errors, _ = verify()
        self.assertTrue(any("smaller" in err for err in errors))
        self.assertTrue(any("intrusions" in err for err in errors))
        spec["outer_diameter_mm"][trunk.GlobalId] = 120
        mat[0, 3] = 0.06
        api.run("geometry.edit_object_placement", model, product=obj, matrix=mat)
        errors, _ = verify()
        self.assertFalse(any("intrusions" in err for err in errors))
        self.assertTrue(any("disconnected" in err for err in errors))
        networks.pop(obj.GlobalId)
        self.assertTrue(any("unlabeled" in err for err in verify()[0]))

    def test_script_receipt_roundtrip(self):
        import shutil
        import sys

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for mod in (e, py_check):
                shutil.copy(mod.__file__, root)
            script = root / "solution.py"
            script.write_text(
                "import sys, pathlib; pathlib.Path(sys.argv[1]).write_bytes(b'invalid')"
            )
            c = {
                "confirmed": True,
                "files": {
                    str(script): {
                        "argv": ["{ifc}"],
                        "seconds": 2,
                        "ifc": {"routing": True},
                    }
                },
            }
            (root / "contract.json").write_text(json.dumps(c))
            subprocess.run(
                [sys.executable, str(root / "py_check.py"), "5"],
                check=True,
                capture_output=True,
            )
            result = e.audit(c, "final", root)
            self.assertEqual(result["status"], "errors")
            self.assertIn("incomplete STEP", result["errors"][0])

    def test_terminal_ownership(self):
        boxes = {"a": [0, 0, -10, 10, 2, -5], "b": [0, 20, -10, 10, 22, -5]}
        networks = {"a": "power", "b": "cooling"}
        terminals = [
            dict(service="power", role="feed", point=[1, 1], reach=1, source="one"),
            dict(service="cooling", role="feed", point=[1, 21], reach=1, source="two"),
        ]

        def check():
            errors, warnings = [], []
            e.check_terminals(boxes, networks, terminals, errors, warnings)
            return errors, warnings

        self.assertEqual(check(), ([], []))
        terminals[1]["point"] = [1, 1]
        errors, warnings = check()
        self.assertIn("cooling feed", errors[0])
        self.assertIn("shared feed", warnings[0])
        terminals.pop()
        self.assertIn("missing independent feed", check()[0][0])
        terminals.append(
            dict(
                service="power",
                role="consumer",
                point=[1, 1, 1],
                reach=5,
                source="three",
            )
        )
        self.assertIn("consumer", check()[0][0])
        terminals[-1]["reach"] = -2
        with self.assertRaises(ValueError):
            check()

    def test_ambiguous_quantile(self):
        mixed = b"99.6% annual dry bulb (0.4% cold tail) is **41.0 deg F**."
        self.assertIn("ambiguous quantity", self.inspect("basis.md", mixed, {})[1][0])
        clear = b"99.6% annual dry bulb is 41.0 deg F. Heater not required.\\nCold tail: 0.4%."
        self.assertEqual(self.inspect("basis.md", clear, {}), ([], []))
        with zipfile.ZipFile(buf := io.BytesIO(), "w") as z:
            z.writestr("basis.md", mixed)
        self.assertIn(
            "ambiguous quantity",
            self.inspect("package.zip", buf.getvalue(), {"members": {"basis.md": {}}})[
                1
            ][0],
        )

    def test_reserve_and_evidence(self):
        from types import SimpleNamespace

        book = {
            "T": {"A1": SimpleNamespace(value=99.5), "B1": SimpleNamespace(value=99.5)}
        }

        def verify(**extra):
            rule = dict(
                name="demand",
                reported="T!B1",
                terms=[[1, "T!A1"]],
                critical=True,
                source="adopted limit",
                max=100,
            )
            rule.update(extra)
            errors, warnings = [], []
            e.crosscheck(book, [rule], "report", errors, warnings)
            return errors, warnings

        self.assertIn("review required", verify()[0][0])
        self.assertIn(
            "required reserve", verify(min_reserve=1, review_evidence="checked")[0][0]
        )
        self.assertIn("required reserve", verify(uncertainty=0.7)[0][0])
        self.assertIn(
            "near limit",
            verify(min_reserve=0.4, review_evidence="independent calculation")[1][0],
        )
        self.assertEqual(verify(max=120), ([], []))
        self.assertIn("source", verify(source="", max=120)[0][0])

    def test_equipment_structure_contacts(self):
        import engineering as e

        # Flush side-face contact (0 mm gap) between equipment and wall must be flagged
        blocks = {
            "CRAH-1": [600.0, 0.0, 0.0, 1800.0, 900.0, 2000.0],
            "WALL-S": [0.0, -200.0, -900.0, 27000.0, 0.0, 3600.0],
            "SLAB-F": [0.0, 0.0, -300.0, 27000.0, 21000.0, 0.0],
        }
        hits, _ = e.geometry(blocks, gap=1e-5)
        pairs = {(min(a, b), max(a, b)): d for a, b, d in hits}
        self.assertIn(("CRAH-1", "WALL-S"), pairs)
        self.assertEqual(pairs[("CRAH-1", "WALL-S")], 0.0)
        # Verify equipment+structure sets exist in engineering.ifc_boxes source
        src = Path(e.__file__).read_text()
        self.assertIn("flush equipment-structure contacts (0 mm gap", src)
        self.assertIn('routing_info["names"]', src)
        self.assertIn('obj.is_a("IfcDistributionElement")', src)

    def test_bridge(self):
        import harness

        class Local:
            instruction = "Write output/answer.json"
            workdir = "/tmp"

            def time_left(self):
                return 1000

            async def exec(self, cmd, timeout_sec):
                r = subprocess.run(
                    ["bash", "-c", cmd],
                    capture_output=True,
                    timeout=timeout_sec,
                    text=True,
                )
                return {"exit_code": r.returncode, "output": r.stdout + r.stderr}

            async def log(self, text):
                pass

        s = Local()
        p = asyncio.run(harness._prepare(s))
        self.assertIsNotNone(p)
        try:
            self.assertIn("contract.json", harness._guidance(s, p))
            self.assertTrue((Path(p) / "routing.py").is_file())
            s.instruction = "IFC4 routing"
            self.assertIn("routing.plan", harness._guidance(s, p))
            self.assertIn("errors", asyncio.run(harness._audit(s, p, "save")))
            s.time_left = lambda: 20
            self.assertIsNone(asyncio.run(harness._prepare(s)))
            self.assertFalse(asyncio.run(harness._audit(s, p, "final")))
        finally:
            shutil.rmtree(p)


if __name__ == "__main__":
    unittest.main()
