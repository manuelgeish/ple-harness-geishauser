import unittest

import engineering as e
import routing as r


def row(y):
    return {
        "name": str(y),
        "span": [10, 110],
        "across": y,
        "reach": 12,
        "minimum": 0.8,
        "source": "plan",
    }


class RoutingTests(unittest.TestCase):
    def test_jacket_and_cross(self):
        self.assertEqual(r.jacket(10, 2, 16), 16)
        self.assertEqual(r.jacket(10, 2), 14)
        main = r.segment((0, 0, 0), (0, 100, 0), 16)
        for side in (-1, 1):
            b = r.branch(main, (100 * side, 50, 0), 16)
            self.assertEqual(b["a"][0], 8 * side)
            self.assertTrue(r.spacing(main["box"], b["box"]))
            cut = r.trim(b)
            self.assertEqual(cut["length"], b["length"] - 2)
            self.assertEqual((cut["a"][0], cut["b"][0]), (9 * side, 99 * side))
            self.assertEqual(cut["box"], r.segment(cut["a"], cut["b"], 16)["box"])
        with self.assertRaises(ValueError):
            r.trim(r.segment((0, 0, 0), (2, 0, 0), 16))
        with self.assertRaises(ValueError):
            r.branch(main, (1, 50, 0), 2)
        with self.assertRaises(ValueError):
            r.branch(main, (50, 150, 0), 2)
        with self.assertRaises(ValueError):
            r.segment((0, 0, 0), (1, 1, 0), 2)

    def test_repairs(self):
        main = r.segment((0, 0, 0), (0, 100, 0), 10, 4)
        for a, b, want in [
            ((0, 99, 0), (0, 200, 0), (0, 100, 0)),
            ((0, 0, 40), (0, 0, 1), (0, 0, 2)),
            ((4, 100, 0), (50, 100, 0), (5, 100, 0)),
        ]:
            self.assertEqual(
                r.repair_joint(main, r.segment(a, b, 10, 4), 10, 4)["a"], want
            )
        with self.assertRaises(ValueError):
            r.repair_joint(main, r.segment((-10, 50, 0), (10, 50, 0), 10), 10)

    def test_clipped_union(self):
        boxes = [
            (0, -1, 0, 40, 1, 2),
            (20, -1, 0, 60, 1, 2),
            (90, -1, 0, 200, 1, 2),
            (0, 20, 0, 100, 22, 2),
        ]
        self.assertAlmostEqual(r.coverage(boxes, row(0)), 0.7)
        self.assertAlmostEqual(
            r.coverage(
                [(y, x, z, v, u, w) for x, y, z, u, v, w in boxes], dict(row(0), axis=1)
            ),
            0.7,
        )

    def test_fed_component(self):
        boxes = {"a": (0, 0, 0, 20, 2, 2), "b": (25, 0, 0, 110, 2, 2)}
        networks = dict.fromkeys(boxes, "power")
        spec = {
            "rows": [row(0)],
            "terminals": [
                {"service": "power", "role": role, "point": [x, 0], "reach": 1}
                for role, x in [("feed", 0), ("consumer", 110)]
            ],
        }
        for gap, expected in [(0, 2), (5, 0)]:
            roots, errors = {}, []
            e.geometry(boxes, networks, joint_gap=gap, components=roots)
            r.audit(boxes, networks, roots, spec, errors)
            self.assertEqual(len(errors), expected)

    def test_corner_not_connection(self):
        boxes = {"a": (0, 0, 0, 1, 1, 1), "b": (1, 1, 0, 2, 2, 1)}
        self.assertTrue(e.geometry(boxes, dict.fromkeys(boxes, "water"))[1])

    def test_pairing_and_constraints(self):
        args = ([row(10), row(30)], (0, 20), [0, 50, 120], [0], 2)
        best = r.plan(*args)
        self.assertEqual(len(best["parts"]), 1)
        self.assertEqual(best["spine"], 0)
        self.assertEqual(best["coverage"], [1, 1])
        self.assertIsNone(r.plan(*args, consumers=[((100, 100), 2)]))
        self.assertIsNone(r.plan(*args, bounds=(0, 0, 0, 80, 40, 10)))

    def test_repair_levels_and_shift(self):
        args = (
            [row(20)],
            (0, 20),
            [0],
        )
        block = [(10, 18, -2, 90, 22, 2)]
        self.assertIsNone(r.plan(*args, [0], 2, obstacles=block))
        self.assertEqual(
            r.plan(*args, [0, 10], 2, obstacles=block, stack=6)["level"], 10
        )
        self.assertIsNone(r.plan(*args, [0, 10], 2, obstacles=block, stack=8))
        self.assertEqual(
            r.plan(*args, [0], 2, obstacles=block, shifts=[0, 5])["shift"], 5
        )

    def test_clearances(self):
        a, b = (0, 0, 0, 10, 10, 2), (0, 0, 5, 10, 10, 7)
        self.assertTrue(r.spacing(a, b, 3, 3))
        self.assertFalse(r.spacing(a, b, 4))
        self.assertFalse(r.spacing(a, b, 0, 4))
        self.assertTrue(r.spacing(a, (14, 0, 0, 16, 2, 2), 8, 4))

    def test_multi_service(self):
        args = {
            "rows": [row(20)],
            "feed": (0, 20),
            "spines": [0],
            "levels": [0, 5],
            "width": 2,
        }
        jobs = {"power": args, "tray": args}
        rules = [{"services": ["power", "tray"], "stack": 3}]
        layout = r.coordinate(jobs, rules)
        self.assertEqual({p["level"] for p in layout["services"].values()}, {0, 5})
        self.assertIsNone(r.coordinate(jobs, rules, budget=1))
        rules[0]["separation"] = 4
        self.assertIsNone(r.coordinate(jobs, rules))

    def test_joint_search_keeps_longer_feasible_alternative(self):
        west = {
            "rows": [row(10), row(30)],
            "feed": (0, 0),
            "spines": [0],
            "levels": [0],
            "width": 2,
        }
        east = {
            "rows": [row(20)],
            "feed": (120, 20),
            "spines": [120],
            "levels": [0],
            "width": 2,
        }
        layout = r.coordinate({"west": west, "east": east})
        self.assertIsNotNone(layout)
        self.assertGreater(
            layout["services"]["west"]["length"], r.plan(**west)["length"]
        )
