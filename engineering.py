"""Offline engineering tools. Only inspect declared outputs and the public brief."""

import csv
import io
import json
import math
import os
import re
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path, PurePosixPath

HOME = Path(__file__).resolve().parent
LIMIT = 64 * 1024**2
JOINT_GAP = 3  # mm between two parts of one service that still count as connected
# Supports carry the runs, so their contact is intended.
SUPPORT = re.compile(r"(?i)(?<![a-z])(?:sup|supports?|hng|hangers?|brackets?|trapezes?|clamps?)(?![a-z])")
EXT = r"zip|xlsx|docx|pdf|ifc|dxf|csv|json|md|py|txt"


def workflows(text):
    modes = []
    for mode, pattern in [
        ("geometry", r"\b(ifc4?|dxf|bim|clashes|clash-free|routing)\b"),
        (
            "design",
            r"\b(minimi[sz]e|optimi\w+|calculat\w+|constraint\w*|sizing|loads?|costs?|xlsx)\b",
        ),
        ("records", r"\b(openproject|work package|tracker|backlog|document store)\b"),
        ("review", r"\b(memo\w*|letter|review|docx|disposition)\b"),
    ]:
        if re.search(pattern, text, re.IGNORECASE):
            modes.append(mode)
    return modes or ["general"]


def infer(text):
    """Conservative seed. The worker reconciles it with the full instruction."""
    text = re.sub(r"(?m)^#{1,6}\s+(?=\d+\.)", "", text.replace("**", ""))
    files = {}
    paths = re.findall(
        r"(?i)(?:write|save|produce|return|deliver|submit|output|as|to|at)\s+"
        r"(?:[^\n`]{0,45}?\s+)?[`'\" ]*([\w./-]+\.(?:" + EXT + r"))\b",
        text,
    )
    paths += re.findall(
        r"`((?:/[\w./-]+/)?(?:output|submission)/[\w./-]+\.(?:" + EXT + r"))`", text
    )
    archives = [p for p in paths if p.endswith(".zip")]
    archives = [
        p for p in archives if not any(other.endswith("/" + p) for other in archives)
    ]
    script = re.search(
        r"(?i)(?:one |single )?(?:self-contained )?python script at [` ]*([\w./-]+\.py)",
        text,
    )
    if script and "sys.argv[1]" in text and re.search(r"(?i)IFC4? file", text):
        limit = re.search(r"(?i)headless in (\d+) s", text)
        files[script[1]] = {
            "argv": ["{ifc}"],
            "seconds": int(limit[1]) if limit else 120,
            "ifc": {
                "routing": True,
                "require_rows": bool(re.search(r"(?i)every (?:rack )?row", text)),
                "validate_ifc": "express_rules" in text,
                "require_inventory": "express_rules" in text,
            },
        }
    elif archives:
        for path in dict.fromkeys(archives):
            files[path] = {"members": {}}
        if len(files) == 1:
            members = next(iter(files.values()))["members"]
            for var, values in re.findall(
                r"\b([A-Z])\s+(?:in|∈)\s*\{([\w, -]+)\}", text
            ):
                for name in re.findall(r"`([\w./-]+\.(?:" + EXT + r"))`", text):
                    if re.search(r"(?<![a-zA-Z0-9])" + var + r"(?![a-zA-Z0-9])", name):
                        for val in values.split(","):
                            members[
                                re.sub(
                                    r"(?<![a-zA-Z0-9])" + var + r"(?![a-zA-Z0-9])",
                                    val.strip(),
                                    name,
                                )
                            ] = {}
            for name in re.findall(
                r"(?m)^(?:\d+\.|#+|[-*])\s+`([\w./-]+\.(?:" + EXT + r"))`", text
            ):
                if not name.endswith(".zip") and not any(
                    re.search(r"[_-]" + v + r"\.", name)
                    for v in re.findall(r"\b([A-Z])\s+(?:in|∈)\s*\{", text)
                ):
                    members.setdefault(name, {})
            package = next(iter(files.values()))
            for member in re.findall(
                r"(?m)^\|\s*`([\w./-]+\.(?:" + EXT + r"))`\s*\|", text
            ):
                members.setdefault(member, {})
            for member in re.findall(r"(?i)containing\s+`([\w./-]+\.xlsx)`", text):
                members.setdefault(member, {})
            for base, first, second, third in re.findall(
                r"`([\w/-]+)(\.\w+)`,\s*`(\.\w+)` or `(\.\w+)`", text
            ):
                package.setdefault("one_of", []).append(
                    [base + ext for ext in (first, second, third)]
                )
            for folder, ext in re.findall(r"`([\w/-]+/)`:\s*one `(\.\w+)` per", text):
                package.setdefault("groups", {})[folder + "*" + ext] = None
            if re.search(r"(?i)exactly (?:these )?(?:\w+) files", text):
                package["exact"] = True
            # Explicit sheet/column declarations only. Do not assign ambiguous tables.
            current = None
            for line in text.splitlines():
                match = re.match(r"^(?:\d+\.|#+|[-*])\s+`([^`]+)`", line)
                if match:
                    current = (
                        members.get(match[1]) if match[1].endswith(".xlsx") else None
                    )
                if current is not None:
                    tab = re.search(r"(?i)\bsheet\s+`([^`]+)`", line)
                    if tab:
                        rule = current.setdefault("sheets", {}).setdefault(tab[1], {})
                        tail = line[tab.end() :]
                        if re.search(r"(?i)columns?\b", tail):
                            cols = re.findall(r"`([^`]+)`", tail)
                            if cols:
                                rule["columns"] = cols
            for tab, count in re.findall(
                r"(?im)^\|\s*`([^|`]+)`\s*\|[^\n]*?at least (\d+) rows", text
            ):
                for name, spec in members.items():
                    if name.endswith(".xlsx"):
                        spec.setdefault("sheets", {})[tab] = {"min_rows": int(count)}
    else:
        for path in paths:
            files[path] = {}
    if "design" in workflows(text):
        for path, spec in files.items():
            for n, child in [(path, spec), *spec.get("members", {}).items()]:
                if n.lower().endswith(".xlsx"):
                    child["require_checks"] = True
    requirements = []
    for line in text.splitlines():
        if re.search(
            r"\b(must|shall|at least|at most|never|required)\b", line, re.IGNORECASE
        ):
            requirements.append({"rule": line.strip()[:400], "evidence": ""})
    return {
        "modes": workflows(text),
        "files": files,
        "requirements": requirements[:50],
        "confirmed": False,
    }


def best_feasible(candidates, margins, objective, seconds=30, maximize=False):
    """Enumerate or improve generated candidates. Nonnegative margins are feasible."""
    end = time.monotonic() + seconds
    best = None
    for candidate in candidates:
        if time.monotonic() >= end:
            break
        checks = dict(margins(candidate))
        if not checks or any(not math.isfinite(v) or v < 0 for v in checks.values()):
            continue
        value = objective(candidate)
        if math.isfinite(value) and (
            best is None or (value > best[0] if maximize else value < best[0])
        ):
            import copy

            best = (value, copy.deepcopy(candidate), checks)
    return best


def route(start, goal, obstacles, bounds, step, radius, max_nodes=50000):
    """Shortest six-neighbour grid path in mm, checking entire edges against
    inflated obstacles. Start/goal must share a grid. Bounds apply to centreline.
    Use radius for half outer size plus clearance. None means no path in budget.
    """
    import heapq

    start, goal = tuple(start), tuple(goal)
    if step <= 0 or radius < 0 or any((a - b) % step for a, b in zip(start, goal)):
        raise ValueError("use one grid and positive step")

    def inside(p):
        return all(bounds[i] <= v <= bounds[i + 3] for i, v in enumerate(p))

    boxes = [
        tuple(b[i] + (-radius if i < 3 else radius) for i in range(6))
        for b in obstacles
    ]

    def blocked(a, b):
        return any(
            all(
                max(a[i], b[i]) >= box[i] and min(a[i], b[i]) <= box[i + 3]
                for i in range(3)
            )
            for box in boxes
        )

    if not inside(start) or not inside(goal) or blocked(start, start):
        return None
    dist = {start: 0}
    prev = {start: None}
    queue = [(0, 0, start)]
    while queue and max_nodes > 0:
        _, cost, p = heapq.heappop(queue)
        if cost != dist[p]:
            continue
        max_nodes -= 1
        if p == goal:
            path = []
            while p is not None:
                path.append(p)
                p = prev[p]
            return path[::-1]
        for axis in range(3):
            for direction in (-step, step):
                q = list(p)
                q[axis] += direction
                q = tuple(q)
                if (
                    cost + step >= dist.get(q, math.inf)
                    or not inside(q)
                    or blocked(p, q)
                ):
                    continue
                prev[q] = p
                dist[q] = cost + step
                estimate = sum(abs(a - b) for a, b in zip(q, goal))
                heapq.heappush(queue, (dist[q] + estimate, dist[q], q))
    return None


def check_terminals(boxes, networks, terminals, errors, warnings):
    """Check declared service points against only their own segments, in mm."""
    feeds = set()
    locations = {}
    for item in terminals:
        service = item["service"]
        role = item["role"]
        point = tuple(map(float, item["point"]))
        reach = float(item["reach"])
        if (
            role not in ("feed", "consumer")
            or len(point) not in (2, 3)
            or not service
            or reach < 0
            or not all(map(math.isfinite, (*point, reach)))
        ):
            raise ValueError("invalid service terminal")
        if not str(item.get("source") or "").strip():
            errors.append(f"missing terminal source for {service} {role}")
        if role == "feed":
            feeds.add(service)
            locations.setdefault(point, set()).add(service)

        def distance(box, point=point):
            return math.sqrt(
                sum(
                    max(box[i] - v, 0, v - box[i + 3]) ** 2 for i, v in enumerate(point)
                )
            )

        nearest = min(
            (
                distance(boxes[k])
                for k, v in networks.items()
                if v == service and k in boxes
            ),
            default=math.inf,
        )
        if nearest > reach + 1e-5:
            errors.append(
                f"{service} {role} {point}: nearest own segment {nearest:.2f} mm, limit {reach:g} mm"
            )
    for service in sorted(set(networks.values()) - feeds):
        errors.append(f"{service}: missing independent feed coordinates")
    for point, services in locations.items():
        if len(services) > 1:
            warnings.append(
                f"shared feed {point} for {sorted(services)}: confirm separately on each drawing"
            )


def outer_pipes(model, pipes, spec, errors, warnings):
    """Resolve absolute jacket diameters without adding insulation twice."""
    from ifcopenshell.util.element import get_psets

    declared = spec.get("outer_diameter_mm", {})
    if set(declared) - pipes.keys():
        warnings.append("unchecked outer diameter on unknown or unsupported pipe")
    result = {}
    for key, (a, b, r, i) in pipes.items():
        props = get_psets(model.by_guid(key), psets_only=True)
        values = {}
        for group in props.values():
            for field, value in group.items():
                tag = re.sub("[^a-z0-9]", "", field.lower())
                if tag in {
                    "bareodmm",
                    "insulatedodmm",
                    "insulationthicknessmm",
                    "jacketodmm",
                }:
                    values.setdefault(tag, []).append(float(value))
        pad = float(spec.get("padding", {}).get(key, 0))
        if not math.isfinite(pad) or pad < 0:
            raise ValueError("invalid pipe padding")
        candidates = [*values.get("insulatedodmm", []), *values.get("jacketodmm", [])]
        if key in declared:
            candidates.append(float(declared[key]))
        if "insulationthicknessmm" in values:
            thickness = max(values["insulationthicknessmm"])
            if not math.isfinite(thickness) or thickness < 0:
                raise ValueError("invalid insulation thickness")
            if "bareodmm" in values:
                required = max(values["bareodmm"]) + 2 * thickness
                if candidates and max(candidates) + 1e-5 < required:
                    errors.append(
                        f"{key}: outer diameter below bare OD plus twice insulation"
                    )
                candidates.append(required)
            elif not candidates and not pad:
                warnings.append(
                    f"{key}: unchecked insulation, declare outer_diameter_mm"
                )
        if any(not math.isfinite(v) or v <= 0 for v in candidates):
            raise ValueError("invalid outer diameter")
        if candidates and min(candidates) + 1e-5 < 2 * r:
            warnings.append(
                f"{key}: IFC solid wider than declared envelope, confirm units"
            )
        if key in declared and float(declared[key]) + 1e-5 < max([2 * r, *candidates]):
            errors.append(f"{key}: declared outer diameter smaller than IFC envelope")
        if not candidates and not pad:
            warnings.append(
                f"{key}: unchecked pipe envelope, supply outer_diameter_mm including insulation"
            )
        result[key] = (a, b, max([r + pad, *[d / 2 for d in candidates]]), i)
    return result


def mesh_pairs(model, tolerance, touching=None):
    """Check routes, distribution equipment and proxies against all solids.

    `touching`, a set, receives the pairs that share a face without overlapping.
    """
    from ifcopenshell import geom

    elements = [
        obj
        for obj in model.by_type("IfcElement")
        if obj.Representation and not obj.is_a("IfcOpeningElement")
    ]
    subjects = [
        obj
        for obj in elements
        if (
            obj.is_a("IfcDistributionElement")
            or obj.is_a("IfcFurniture")
            or obj.is_a("IfcBuildingElementProxy")
        )
    ]
    if not subjects or len(elements) < 2:
        return []
    settings = geom.settings()
    settings.set(settings.USE_WORLD_COORDS, True)
    iterator = geom.iterator(settings, model, 1, include=elements)
    if not iterator.initialize():
        raise ValueError("pipe mesh unavailable")
    tree = geom.tree()
    while True:
        tree.add_element(iterator.get())
        if not iterator.next():
            break
    hits = set()
    for mode, results in (
        (
            "intersection",
            tree.clash_intersection_many(
                subjects, elements, tolerance=tolerance / 1000, check_all=True
            ),
        ),
        (
            "collision",
            tree.clash_collision_many(subjects, elements, allow_touching=False),
        ),
    ):
        for c in results:
            if c.a.id() != c.b.id():
                a, b = sorted(model.by_id(o.id()).GlobalId for o in (c.a, c.b))
                hits.add((a, b, mode))
    if touching is not None:
        for c in tree.clash_collision_many(subjects, elements, allow_touching=True):
            if c.a.id() != c.b.id():
                touching.add(
                    tuple(sorted(model.by_id(o.id()).GlobalId for o in (c.a, c.b)))
                )
        touching -= {(a, b) for a, b, _ in hits}
    return sorted(hits)


def check_prose(name, text, warnings):
    """Catch percentile definitions whose next numeric token is another percentile."""
    for n, line in enumerate(text.splitlines(), 1):
        if re.search(
            r"\d+(?:\.\d+)?\s*%[^%\n]{0,100}?\d+(?:\.\d+)?\s*%[^%\n]{0,120}?[-+]?\d+(?:\.\d+)?\s*(?:°|deg(?:rees?)?\s*)[FC]\b",
            line,
            re.I,
        ):
            warnings.append(
                f"ambiguous quantity {name} line {n}: put the governing percentile and temperature on one line, define the complementary percentile separately"
            )


def pipe_axes(model, padding, warnings):
    """Read nominal outer radii and flat end planes, independent of tessellation."""
    import numpy as np
    from ifcopenshell.util.placement import get_local_placement, get_axis2placement
    from ifcopenshell.util.unit import calculate_unit_scale

    mm = calculate_unit_scale(model) * 1000
    pipes = {}
    for pipe in model.by_type("IfcPipeSegment"):
        key = pipe.GlobalId
        try:
            solids = [
                s
                for rep in pipe.Representation.Representations
                if rep.RepresentationIdentifier == "Body"
                for s in rep.Items
            ]
            if len(solids) != 1 or not solids[0].is_a("IfcExtrudedAreaSolid"):
                raise ValueError("need one swept solid")
            solid = solids[0]
            profile = solid.SweptArea
            if not profile.is_a("IfcCircleProfileDef"):
                raise ValueError("noncircular profile")
            pose = get_local_placement(pipe.ObjectPlacement)
            if solid.Position:
                pose = pose @ get_axis2placement(solid.Position)
            origin = np.zeros(3)
            if profile.Position:
                origin[:2] = profile.Position.Location.Coordinates
            direction = np.asarray(solid.ExtrudedDirection.DirectionRatios, dtype=float)
            direction /= np.linalg.norm(direction)
            if abs(abs(direction[2]) - 1) > 1e-10:
                raise ValueError("oblique extrusion")
            a = (pose[:3, :3] @ origin + pose[:3, 3]) * mm
            b = a + pose[:3, :3] @ direction * solid.Depth * mm
            radius = float(profile.Radius) * mm + padding.get(key, 0)
            axes = np.flatnonzero(abs(b - a) > 1e-5)
            if len(axes) != 1 or not np.isfinite([*a, *b, radius]).all() or radius <= 0:
                raise ValueError("non-axis-aligned or invalid")
            pipes[key] = (
                tuple(map(float, a)),
                tuple(map(float, b)),
                radius,
                int(axes[0]),
            )
        except (AttributeError, TypeError, ValueError, RuntimeError, IndexError) as exc:
            warnings.append(f"{key}: nominal pipe geometry unchecked ({exc})")
    return pipes


def pipe_gap(first, second):
    """Signed axial separation in mm. None means no supported joint.
    Perpendicular cylinder intersections require overlapping the two circular
    cross sections at a common height. Collinear ends use axial distance.
    """
    a, b, r, i = first
    p, q, s, j = second

    def outside(lo, hi, x):
        return max(0, min(lo, hi) - x, x - max(lo, hi))

    if i == j:
        offset = math.sqrt(sum((a[k] - p[k]) ** 2 for k in range(3) if k != i))
        if offset >= r + s:
            return None
        return max(min(a[i], b[i]) - max(p[i], q[i]), min(p[i], q[i]) - max(a[i], b[i]))
    dx = outside(a[i], b[i], p[i])
    dy = outside(p[j], q[j], a[j])
    z = abs(a[3 - i - j] - p[3 - i - j])
    if z < 1e-5:
        return max(dx - s, dy - r)
    # The remaining cross-section chords must meet on the common normal.
    if dx > s or dy > r:
        return None
    return max(
        dx - s,
        dy - r,
        z - math.sqrt(max(0, s * s - dx * dx)) - math.sqrt(max(0, r * r - dy * dy)),
    )


def pipe_joints(pipes, networks, joint_gap=0):
    """Return all intrusions and a separate set of plausible service contacts."""
    if not math.isfinite(joint_gap) or joint_gap < 0:
        raise ValueError("invalid joint gap")
    intrusions, contacts = [], set()
    keys = sorted(pipes)
    for n, k in enumerate(keys):
        for j in keys[:n]:
            distance = pipe_gap(pipes[k], pipes[j])
            if distance is None:
                continue
            if distance < -1e-5:
                intrusions.append((j, k, round(-distance, 6)))
            if (
                networks.get(k)
                and networks[k] == networks.get(j)
                and -1e-5 <= distance <= joint_gap + 1e-5
            ):
                a, b, _, i = pipes[k]
                p, q, _, h = pipes[j]
                if i != h and abs(a[3 - i - h] - p[3 - i - h]) > 1e-5:
                    continue
                if i == h and any(abs(a[t] - p[t]) > 1e-5 for t in range(3) if t != i):
                    continue
                contacts.add((j, k))
    return intrusions, contacts


def geometry(
    boxes,
    networks=None,
    allowed=(),
    tolerance=0,
    gap=0,
    *,
    joint_gap=0,
    pipes=None,
    components=None,
):
    """Sweep axis-aligned outer boxes in mm. Return candidates, not solid intersections."""
    if min(tolerance, gap) < 0 or not all(map(math.isfinite, (tolerance, gap))):
        raise ValueError("invalid distance")
    if not math.isfinite(joint_gap) or joint_gap < 0:
        raise ValueError("invalid connection tolerance")
    pipes = pipes or {}
    ignore = {frozenset(pair) for pair in allowed}
    active, clashes, disconnected = [], [], []
    parent = {key: key for key in boxes}

    def root(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    networks = networks or {}
    if set(networks) - set(boxes):
        raise ValueError("unknown network elements")
    _, contacts = pipe_joints(pipes, networks, joint_gap)
    for k, j in contacts:
        parent[root(k)] = root(j)
    for k, b in sorted(boxes.items(), key=lambda pair: pair[1][0]):
        if (
            len(b) != 6
            or not all(map(math.isfinite, b))
            or any(b[i] >= b[i + 3] for i in range(3))
        ):
            raise ValueError("invalid bounding box " + k)
        active = [
            j
            for j in active
            if boxes[j][3] + max(tolerance, gap, joint_gap) + 1e-5 >= b[0]
        ]
        for j in active:
            a = boxes[j]
            overlap = min(min(b[i + 3], a[i + 3]) - max(b[i], a[i]) for i in range(3))
            if (
                k in networks
                and networks[k] == networks.get(j)
                and not (k in pipes and j in pipes)
                and overlap >= -joint_gap - 1e-5
                and sum(
                    min(b[i + 3], a[i + 3]) - max(b[i], a[i]) > 1e-5 for i in range(3)
                )
                >= 2
            ):
                parent[root(k)] = root(j)
            if (overlap > tolerance or (gap > 0 and overlap > -gap)) and frozenset(
                (k, j)
            ) not in ignore:
                clashes.append((j, k, round(overlap, 4)))
        active.append(k)
    for service in sorted(set(networks.values())):
        groups = {root(k) for k, v in networks.items() if v == service}
        if len(groups) > 1:
            disconnected.append((service, len(groups)))
    if components is not None:
        components.update({k: root(k) for k in networks})
    return clashes, disconnected


def check_inventory(model, spec, errors):
    """Compare independent drawing inventory to reopened IFC objects."""

    if spec.get("validate_ifc"):
        import ifcopenshell.validate as validator
        from ifcopenshell.util.unit import calculate_unit_scale

        if model.schema != "IFC4" or not math.isclose(
            calculate_unit_scale(model), 0.001
        ):
            errors.append("expected IFC4 with millimetre project units")
        logger = validator.json_logger()
        validator.validate(model, logger, express_rules=True)
        for finding in logger.statements[:5]:
            errors.append("IFC validation " + str(finding.get("message"))[:250])
        ids = [x.GlobalId for x in model.by_type("IfcRoot")]
        if len(set(ids)) != len(ids) or not all(ids):
            errors.append("missing or duplicate GlobalId")
        from ifcopenshell.util.element import get_aggregate

        for kind, parent in (
            ("IfcSite", "IfcProject"),
            ("IfcBuilding", "IfcSite"),
            ("IfcBuildingStorey", "IfcBuilding"),
        ):
            for obj in model.by_type(kind):
                root = get_aggregate(obj)
                if root is None or not root.is_a(parent):
                    errors.append(f"{kind} missing {parent} aggregate")
        for kind in ("IfcProject", "IfcSite", "IfcBuilding", "IfcBuildingStorey"):
            if not model.by_type(kind):
                errors.append("missing " + kind)
    inv = spec.get("inventory", {})
    if spec.get("require_inventory"):
        for key in (
            "services",
            "elements",
            "source",
            "row_count",
            "consumer_counts",
            "feeds",
        ):
            if not inv.get(key):
                errors.append("missing independent inventory " + key)
    if not inv:
        return
    if not set(inv.get("consumer_counts", {})) <= set(inv["services"]):
        errors.append("unknown consumer service in inventory")
    if set(inv["services"]) != set(spec.get("networks", {}).values()):
        errors.append("inventory service mismatch")
    rows = spec.get("rows", [])
    if inv.get("row_count") != len({r["name"] for r in rows}) or len(rows) != inv.get(
        "row_count"
    ):
        errors.append("inventory row count mismatch")
    for row in rows:
        if set(row.get("services", inv["services"])) != set(inv["services"]):
            errors.append("incomplete row service coverage")
    for service, count in inv.get("consumer_counts", {}).items():
        if spec.get("consumer_counts", {}).get(service) != count:
            errors.append("inventory consumer mismatch " + service)
    for service in inv["services"]:
        feed = inv.get("feeds", {}).get(service)
        if not feed or not any(
            t["service"] == service and t["role"] == "feed" and t["point"] == feed
            for t in spec.get("terminals", [])
        ):
            errors.append("drawing feed mismatch " + service)
    for item in inv.get("elements", []):
        objs = [
            o
            for o in model.by_type(item["class"])
            if all(getattr(o, k, None) == v for k, v in item.get("where", {}).items())
        ]
        if len(objs) != item["count"]:
            errors.append(
                f"{item['class']} {item.get('where', {})}: {len(objs)} expected {item['count']}"
            )
        for obj in objs:
            for group, props in item.get("psets", {}).items():
                from ifcopenshell.util.element import get_psets

                psets = get_psets(obj, psets_only=True)
                if group not in psets or set(props) - psets[group].keys():
                    errors.append(f"{obj.GlobalId} incomplete {group}")
    for claim in inv.get("notes", []):
        if len(claim["sources"]) < 2 or max(claim["sources"].values()) - min(
            claim["sources"].values()
        ) > claim.get("tolerance", 0):
            if not claim.get("resolution"):
                errors.append("unresolved drawing discrepancy " + claim["name"])


def ifc_boxes(path, padding=None, *, routing_info=None):
    """IfcOpenShell tessellates in SI, including placement transforms."""
    import ifcopenshell
    from ifcopenshell import geom

    model = ifcopenshell.open(str(path))
    if routing_info is not None:
        routing_info["blocks"] = {}
        routing_info["equipment"] = set()
        routing_info["structure"] = set()
        routing_info["names"] = {
            obj.GlobalId: (obj.Name or obj.is_a())
            for obj in model.by_type("IfcElement")
            if obj.GlobalId
        }
        routing_info["pipes"] = pipe_axes(model, {}, routing_info["warnings"])
        spec = routing_info.get("spec", {"padding": padding or {}})
        check_inventory(model, spec, routing_info.setdefault("errors", []))
        routing_info["outer"] = outer_pipes(
            model,
            routing_info["pipes"],
            spec,
            routing_info.setdefault("errors", []),
            routing_info["warnings"],
        )
        try:
            routing_info["touching"] = set()
            hits = mesh_pairs(
                model, spec.get("tolerance", 0), routing_info["touching"]
            )
            if hits:
                names = routing_info["names"]
                fmt_hits = [
                    (f"{names.get(a, a)} ({a})" if a in names else a,
                     f"{names.get(b, b)} ({b})" if b in names else b,
                     mode)
                    for a, b, mode in hits[:4]
                ]
                routing_info.setdefault("errors", []).append(
                    f"mesh findings {len(hits)} {fmt_hits}: inspect joints independently"
                )
        except (RuntimeError, ValueError, TypeError, AttributeError) as exc:
            routing_info.setdefault("errors", []).append(
                f"unchecked mesh intersections: {exc}"
            )
        routing_info["routes"] = {
            obj.GlobalId
            for kind in ("IfcFlowSegment", "IfcFlowFitting")
            for obj in model.by_type(kind)
        }
    settings = geom.settings()
    settings.set(settings.USE_WORLD_COORDS, True)
    boxes, skipped = {}, []
    for obj in model.by_type("IfcElement"):
        if not obj.Representation or obj.is_a("IfcOpeningElement"):
            continue
        key = obj.GlobalId
        try:
            shape = geom.create_shape(settings, obj)
            verts = shape.geometry.verts
            pad = (padding or {}).get(key, 0)
            if not math.isfinite(pad) or pad < 0:
                raise ValueError("padding")
            if routing_info is not None and key in routing_info["outer"]:
                a, b, r, i = routing_info["outer"][key]
                boxes[key] = [
                    fn(a[k], b[k]) + (sign * r if k != i else 0)
                    for fn, sign in ((min, -1), (max, 1))
                    for k in range(3)
                ]
                continue
            boxes[key] = [
                fn(verts[i::3]) * 1000 + sign * pad
                for fn, sign in ((min, -1), (max, 1))
                for i in range(3)
            ]
            if routing_info is not None and len(verts) == 24:
                # The two mesh algorithms can miss coincident side faces.
                # Require all eight distinct corners and a closed full box volume.
                from ifcopenshell.util.shape import get_volume

                points = set(zip(verts[::3], verts[1::3], verts[2::3]))
                axes = [set(verts[i::3]) for i in range(3)]
                if len(points) == 8 and all(len(axis) == 2 for axis in axes):
                    volume = math.prod(max(axis) - min(axis) for axis in axes)
                    if math.isclose(get_volume(shape.geometry), volume, rel_tol=1e-7):
                        routing_info["blocks"][key] = [
                            fn(axis) * 1000 for fn in (min, max) for axis in axes
                        ]
                        if obj.is_a("IfcDistributionElement") and not (
                            obj.is_a("IfcFlowSegment") or obj.is_a("IfcFlowFitting")
                        ):
                            routing_info["equipment"].add(key)
                        elif obj.is_a("IfcFurniture"):
                            routing_info["equipment"].add(key)
                        elif (
                            obj.is_a("IfcWall")
                            or obj.is_a("IfcColumn")
                            or obj.is_a("IfcBeam")
                        ):
                            routing_info["structure"].add(key)
        except (RuntimeError, ValueError):
            skipped.append(key)
    return boxes, skipped


def number(value):
    """Use decimal arithmetic on exported values. Never silently substitute zero."""
    from decimal import Decimal

    if isinstance(value, bool) or value is None:
        raise ValueError("missing numeric value")
    v = Decimal(str(value))
    if not v.is_finite():
        raise ValueError("non-finite value")
    return v


def crosscheck(book, rules, label, errors, warnings):
    """Independent workbook recalculation from cells or weighted source columns.
    A term is [multiplier, cell, ...]. Each cell is 'Sheet!A1'. Table terms
    use column headers and are reduced across all populated data rows.
    """
    from decimal import DecimalException

    def cell(ref):
        sheet, coord = ref.rsplit("!", 1)
        return number(book[sheet][coord].value)

    def evaluate(rule):
        terms = rule["terms"]
        if not terms or any(len(t) < 2 for t in terms):
            raise ValueError("need source terms")

        def compute(get):
            return sum(
                number(f) * math.prod(get(c) for c in cols) for f, *cols in terms
            )

        if "table" not in rule:
            if any(
                rule["reported"].casefold().replace("$", "")
                == ref.casefold().replace("$", "")
                for _, *refs in terms
                for ref in refs
            ):
                raise ValueError("reported cell cannot verify itself")
            parts = [number(f) * math.prod(cell(c) for c in cols) for f, *cols in terms]
            stress = number(rule.get("stress_fraction", 0))
            if stress < 0:
                raise ValueError("negative stress")
            return sum(parts), sum(abs(v) for v in parts) * stress
        rows = book[rule["table"]].iter_rows(values_only=True)
        header = next(rows)
        if any(header.count(k) != 1 for t in terms for k in t[1:]):
            raise ValueError("missing or ambiguous source column")
        values = (
            compute(lambda k: number(row[header.index(k)]))
            for row in rows
            if any(v is not None for v in row)
        )
        first = next(values)
        from itertools import chain

        total = {"sum": sum, "max": max, "min": min}[rule.get("reduce", "sum")](
            chain([first], values)
        )
        stress = number(rule.get("stress_fraction", 0))
        if stress < 0:
            raise ValueError("negative stress")
        return total, abs(total) * stress

    for rule in rules:
        if not isinstance(rule, dict):
            warnings.append(label + " invalid check specification")
            continue
        title = f"{label} {rule.get('name', 'balance')}"
        try:
            calculated, stress_band = evaluate(rule)
            observed = cell(rule["reported"])
            tolerance = number(rule.get("atol", 0))
            uncertainty = number(rule.get("uncertainty", 0))
            guard = number(rule.get("guard_fraction", "0.01"))
            minimum = number(rule.get("min_reserve", 0))
            if minimum < 0:
                raise ValueError("negative required reserve")
            if (rule.get("critical") or minimum > 0) and not {
                "min",
                "max",
            }.intersection(rule):
                errors.append(f"{title} missing limit on critical balance")
            if rule.get("critical") and not str(rule.get("source") or "").strip():
                errors.append(f"{title} missing governing source for critical balance")
            if (
                rule.get("critical")
                and guard == 0
                and minimum == 0
                and uncertainty == 0
            ):
                errors.append(f"{title} missing positive reserve or review band")
            if min(tolerance, uncertainty, guard) < 0:
                raise ValueError("negative tolerance or uncertainty")
            delta = abs(calculated - observed)
            if delta > tolerance:
                errors.append(
                    f"{title} recomputed {calculated:.9g}, reported {observed:.9g}, difference {delta:.7g}"
                )
            if stress_band and stress_band >= guard * abs(calculated):
                warnings.append(
                    f"sensitive: {title} stress range [{calculated - stress_band:.9g}, {calculated + stress_band:.9g}]. Check underlying inputs."
                )
            for side in ("min", "max"):
                if side not in rule:
                    continue
                raw = rule[side]
                limit = (
                    cell(raw) if isinstance(raw, str) and "!" in raw else number(raw)
                )
                margin = (
                    limit - max(calculated, observed)
                    if side == "max"
                    else min(calculated, observed) - limit
                )
                reserve = max(abs(limit) * guard, uncertainty, delta, stress_band)
                msg = f"{title} {side} {limit}, margin {margin:.8g}, review band {reserve:.8g}"
                required = (
                    max(minimum, uncertainty, stress_band, delta)
                    if rule.get("critical")
                    else minimum
                )
                if margin < required:
                    errors.append(f"{msg}, required reserve {required}")
                elif (
                    rule.get("critical")
                    and margin <= reserve
                    and not str(rule.get("review_evidence") or "").strip()
                ):
                    errors.append(f"{msg}, independent sensitivity review required")
                elif margin <= reserve:
                    warnings.append(
                        "near limit: "
                        + msg
                        + "; independently vary inputs and operating regimes"
                    )
        except (
            KeyError,
            ValueError,
            TypeError,
            IndexError,
            DecimalException,
            StopIteration,
            AttributeError,
        ) as exc:
            warnings.append(
                f"{title} unchecked, verify source cells and cached formula values ({exc})"
            )


def table(rows, spec, label, errors):
    header = next(rows, [])
    required = (
        set(spec.get("columns", []))
        | set(spec.get("numeric", []))
        | set(spec.get("formulas", []))
    )
    missing = required - set(header)
    if missing:
        errors.append(f"{label} missing columns {sorted(missing)}")
    count = 0
    sums = {}
    for row in rows:
        if not any(x is not None and x != "" for x in row):
            continue
        count += 1
        data = dict(zip(header, row))
        for col in spec.get("formulas", []):
            if not str(data.get(col)).startswith("="):
                errors.append(f"{label} row {count + 1} {col} needs formula")
        for col in set(spec.get("numeric", [])) | set(spec.get("sums", {})):
            try:
                value = float(data.get(col))
                if not math.isfinite(value):
                    raise ValueError
                sums[col] = sums.get(col, 0) + value
            except (TypeError, ValueError):
                errors.append(f"{label} row {count + 1} {col} not numeric")
        if len(errors) >= 30:
            return
    if count < spec.get("min_rows", 0):
        errors.append(f"{label} {count} data rows, need {spec['min_rows']}")
    for col, expected in spec.get("sums", {}).items():
        if col not in sums or not math.isclose(
            sums[col], expected, rel_tol=1e-8, abs_tol=1e-8
        ):
            errors.append(f"{label} {col} total {sums.get(col)} expected {expected}")


def inspect_file(name, data, spec, errors, warnings, depth=0):
    if not data or len(data) > LIMIT:
        raise ValueError("empty or exceeds audit limit")
    ext = Path(name).suffix.lower()
    if ext in (".zip", ".xlsx", ".docx"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = z.namelist()
            if (
                len(names) > 3000
                or not names
                or sum(i.file_size for i in z.infolist()) > LIMIT * 2
                or len(set(names)) != len(names)
                or any(
                    PurePosixPath(n).is_absolute()
                    or ".." in PurePosixPath(n).parts
                    or "\\" in n
                    for n in names
                )
            ):
                raise ValueError("empty, duplicate, unsafe or oversized archive")
            if z.testzip():
                raise ValueError("bad CRC")
            if ext == ".zip":
                if depth:
                    raise ValueError("nested ZIP unsupported")
                members = spec.get("members", {})
                if not members:
                    warnings.append(name + " no member contract")
                from fnmatch import fnmatchcase

                actual = {n for n in names if not n.endswith("/")}
                known = set(members)
                for options in spec.get("one_of", []):
                    known.update(options)
                    if len(actual.intersection(options)) != 1:
                        errors.append(f"expected exactly one of {options}")
                for pattern, count in spec.get("groups", {}).items():
                    group = {n for n in actual if fnmatchcase(n, pattern)}
                    known.update(group)
                    if not group or (count is not None and len(group) != count):
                        errors.append(
                            f"{pattern}: found {len(group)}, expected {count or 'at least one'}"
                        )
                    if count is None:
                        warnings.append(f"unchecked group count for {pattern}")
                if spec.get("exact") and actual - known:
                    errors.append(f"unexpected files {sorted(actual - known)}")
                for child in sorted(members.keys() - set(names)):
                    errors.append("missing " + child)
                for child in names:
                    if not child.endswith("/"):
                        try:
                            inspect_file(
                                child,
                                z.read(child),
                                members.get(child, {}),
                                errors,
                                warnings,
                                1,
                            )
                        except Exception as exc:
                            errors.append(f"{child}: {exc}")
                return
            ET.fromstring(z.read("[Content_Types].xml"))
            if ext == ".docx":
                doc = ET.fromstring(z.read("word/document.xml"))
                check_prose(
                    name,
                    "\n".join("".join(p.itertext()) for p in doc.findall(".//{*}p")),
                    warnings,
                )
                return
            wb = ET.fromstring(z.read("xl/workbook.xml"))
            titles = {x.attrib["name"] for x in wb.findall(".//{*}sheet")}
            for tab in spec.get("sheets", {}).keys() - titles:
                errors.append(f"{name} missing sheet {tab}")
            if not titles:
                errors.append(name + " no worksheets")
        if (
            spec.get("require_checks")
            and spec.get("checks")
            and not any("max" in r or "min" in r for r in spec["checks"])
        ):
            warnings.append(
                name
                + " unchecked limits: add source-backed bounds for critical quantities"
            )
        if spec.get("require_checks") and not spec.get("checks"):
            warnings.append(name + " lacks independent calculation checks")
        if spec.get("sheets") or spec.get("checks"):
            try:
                import openpyxl
            except ImportError:
                warnings.append(name + " rows unchecked (openpyxl unavailable)")
                return
            book = openpyxl.load_workbook(
                io.BytesIO(data), read_only=True, data_only=False
            )
            try:
                for tab, rule in spec.get("sheets", {}).items():
                    if tab in book:
                        table(
                            book[tab].iter_rows(values_only=True),
                            rule,
                            name + "/" + tab,
                            errors,
                        )
            finally:
                book.close()
            if spec.get("checks"):
                values = openpyxl.load_workbook(
                    io.BytesIO(data), read_only=True, data_only=True
                )
                try:
                    crosscheck(values, spec["checks"], name, errors, warnings)
                finally:
                    values.close()
    elif ext in (".md", ".txt"):
        check_prose(name, data.decode("utf-8-sig", errors="replace"), warnings)
    elif ext == ".csv":
        table(csv.reader(io.StringIO(data.decode("utf-8-sig"))), spec, name, errors)
    elif ext == ".json":
        json.loads(data)
    elif ext == ".pdf":
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-2048:]:
            errors.append(name + " incomplete PDF")
    elif ext == ".py":
        compile(data, name, "exec")
    elif ext == ".dxf":
        try:
            import ezdxf
        except ImportError:
            warnings.append(name + " DXF geometry unchecked (ezdxf unavailable)")
            return
        doc = ezdxf.read(io.StringIO(data.decode("utf-8", "replace")))
        used = {e.dxf.layer for e in doc.modelspace()}
        if not used:
            errors.append(name + " empty modelspace")
        for layer in set(spec.get("layers", [])) - used:
            errors.append(name + " missing layer " + layer)
    elif ext == ".ifc":
        if (
            b"ISO-10303-21;" not in data[:512]
            or b"END-ISO-10303-21;" not in data[-2048:]
        ):
            errors.append(name + " incomplete STEP")
            return
        try:
            with tempfile.NamedTemporaryFile(suffix=".ifc") as f:
                f.write(data)
                f.flush()
                info = (
                    {"warnings": warnings, "errors": errors, "spec": spec}
                    if spec.get("routing")
                    else None
                )
                boxes, skipped = ifc_boxes(
                    f.name, spec.get("padding"), routing_info=info
                )
        except ImportError:
            warnings.append(name + " geometry unchecked (ifcopenshell unavailable)")
            return
        if not boxes or skipped:
            warnings.append(f"{name} {len(boxes)} boxes, skipped {skipped[:5]}")
        if spec.get("routing"):
            if skipped:
                errors.append(f"{name} incomplete routing geometry {skipped[:5]}")
            networks = spec.get("networks") or {}
            joint_gap = spec.get("joint_gap", JOINT_GAP)
            pipes = {k: v for k, v in info["pipes"].items() if k in boxes}
            unknown = set(networks) - info["routes"]
            if unknown:
                errors.append(f"{name} non-route network members {sorted(unknown)[:5]}")
            check_terminals(
                {k: v for k, v in boxes.items() if k in info["routes"]},
                networks,
                spec.get("terminals", []),
                errors,
                warnings,
            )
            names = info.get("names", {})
            def _lbl(gid):
                nm = names.get(gid)
                return f"{nm} ({gid})" if nm else gid

            intrusions, _ = pipe_joints(info["outer"], networks, joint_gap)
            if intrusions:
                fmt_int = [(_lbl(a), _lbl(b), d) for a, b, d in intrusions[:5]]
                errors.append(
                    f"{name} {len(intrusions)} outer pipe intrusions (mm) {fmt_int}. Cut the pipe back to leave a gap of 1 mm, or use fittings."
                )
            blocks = info["blocks"]
            block_hits, _ = geometry(blocks, gap=1e-5)
            equipment = info.get("equipment", set())
            structure = info.get("structure", set())
            overlaps, equip_contacts = [], []
            # Exactly flush solids overlap by 0 mm, yet mesh checkers report some
            # of these contacts as hard clashes, for round and box sections alike.
            flush = {
                (a, b)
                for a, b in info.get("touching", ())
                if a in info["routes"] or b in info["routes"]
            }
            for a, b, depth in block_hits:
                is_route = a in info["routes"] or b in info["routes"]
                is_equip = a in equipment or b in equipment
                is_equip_struct = (
                    (a in equipment and b in structure)
                    or (b in equipment and a in structure)
                )
                if not is_route and not is_equip:
                    continue
                if depth > 0:
                    if is_route or is_equip_struct or (a in equipment and b in equipment):
                        overlaps.append((a, b, depth))
                else:
                    ba, bb = blocks[a], blocks[b]
                    # Count only face contacts (positive extent on 2+ axes)
                    pos = sum(
                        min(ba[i + 3], bb[i + 3]) - max(ba[i], bb[i]) > 1e-5
                        for i in range(3)
                    )
                    if pos >= 2 and is_route:
                        flush.add(tuple(sorted((a, b))))
                    elif pos >= 2 and is_equip_struct:
                        equip_contacts.append((a, b))
            if overlaps:
                fmt_ov = [(_lbl(a), _lbl(b), d) for a, b, d in overlaps[:5]]
                errors.append(
                    f"{name} solid box intrusions (mm) {len(overlaps)} {fmt_ov}"
                )
            intended = {frozenset(pair) for pair in spec.get("allowed", [])}
            flush = sorted(pair for pair in flush if frozenset(pair) not in intended)
            held = [p for p in flush if any(SUPPORT.search(names.get(g, "")) for g in p)]
            if held:
                warnings.append(f"{name} {len(held)} supports touch the runs they carry")
                flush = [pair for pair in flush if pair not in held]
            if flush:
                fmt_fl = [(_lbl(a), _lbl(b)) for a, b in flush[:5]]
                (errors if joint_gap > 0 else warnings).append(
                    f"{name} {len(flush)} flush contacts of routed parts (0 mm gap) {fmt_fl}. "
                    f"A mesh check can count them as clashes. Leave 1 mm: shorten each end, move taps off the face "
                    f"(up to joint_gap {joint_gap:g} mm counts as connected). List a pair in allowed, or set joint_gap=0, only if the brief demands contact."
                )
            if equip_contacts:
                fmt_ec = [(_lbl(a), _lbl(b)) for a, b in equip_contacts[:5]]
                errors.append(
                    f"{name} flush equipment-structure contacts (0 mm gap, a mesh check can count them as clashes, move the equipment 1 mm off) {len(equip_contacts)} {fmt_ec}"
                )
            components = {}
            pairs, groups = geometry(
                boxes,
                spec.get("networks"),
                spec.get("allowed", []),
                spec.get("tolerance", 0),
                spec.get("gap", 0),
                joint_gap=joint_gap,
                pipes=pipes,
                components=components,
            )
            import routing

            routing.audit(
                {k: boxes[k] for k in networks if k in info["routes"]},
                networks,
                components,
                spec,
                errors,
            )
            for service, count in spec.get("consumer_counts", {}).items():
                found = [
                    tuple(t["point"])
                    for t in spec.get("terminals", [])
                    if t["service"] == service and t["role"] == "consumer"
                ]
                if len(set(found)) != count:
                    errors.append(
                        f"{service}: expected {count} distinct consumers, got {len(set(found))}"
                    )
            if spec.get("require_rows") and not spec.get("rows"):
                errors.append("row coverage unchecked. Supply rows where required.")
            if pairs:
                fmt_p = [(_lbl(a), _lbl(b), d) for a, b, d in pairs[:6]]
                warnings.append(
                    f"{name} {len(pairs)} AABB candidates incl. {fmt_p}"
                )
            missing = [k for k in info["routes"] if not networks.get(k)]
            if missing or not networks:
                errors.append(
                    f"{name} incomplete network coverage ({len(missing)} unlabeled flow segments), verify service IDs and endpoints"
                )
            if groups:
                errors.append(f"{name} disconnected envelopes {groups}")


def script_digest(data, spec):
    import hashlib

    return hashlib.sha256(
        data + b"\0" + json.dumps(spec, sort_keys=True).encode()
    ).hexdigest()


def freeze_inventory(contract, home=HOME):
    """Pin source-side expectations separately before generating geometry."""
    selected = {}
    for name, file in contract["files"].items():
        spec = file.get("ifc", {})
        if spec.get("require_inventory"):
            if (
                not spec.get("inventory")
                or not spec.get("rows")
                or not spec.get("terminals")
            ):
                raise ValueError(
                    f"{name}: transcribe drawing inventory, rows and terminals first"
                )
            selected[name] = {
                k: spec.get(k)
                for k in (
                    "inventory",
                    "rows",
                    "terminals",
                    "clearances",
                    "consumer_counts",
                )
            }
    if not selected:
        raise ValueError("no independent routing inventory")
    path = home / "drawing-inventory.json"
    with path.open("x") as target:
        json.dump(selected, target, sort_keys=True)
    return {"status": "inventory saved"}


def source_errors(contract, home):
    errors = []
    files = contract["files"]
    seed = home / "required-ifc.json"
    if seed.exists():
        for name, flags in json.loads(seed.read_text()).items():
            spec = files.get(name, {}).get("ifc", {})
            if any(spec.get(k) != v for k, v in flags.items() if v):
                errors.append(f"{name}: mandatory IFC checks removed")
    path = home / "drawing-inventory.json"
    expected = json.loads(path.read_text()) if path.exists() else {}
    for name, file in files.items():
        spec = file.get("ifc", {})
        if spec.get("require_inventory") and name not in expected:
            errors.append(
                f"{name}: missing drawing inventory. Run engineering.py freeze before routing"
            )
    for name, fields in expected.items():
        current = files.get(name, {}).get("ifc", {})
        for k, v in fields.items():
            if current.get(k) != v:
                errors.append(f"{name}: changed source inventory {k}")
    return errors


def audit(contract, stage="check", home=HOME):
    """Preserve a complete, explicitly confirmed output set across verifier edits."""
    errors, warnings, outputs = [], [], {}
    can_save = stage == "save"
    files = contract["files"]
    errors.extend(source_errors(contract, home))
    if not files and errors:
        return {"status": "errors", "errors": errors}
    if not files:
        return {"status": "unchecked", "warnings": ["no file contract"]}
    for name, spec in files.items():
        path = Path(name)
        try:
            if not path.is_file() or path.is_symlink() or path.stat().st_size > LIMIT:
                raise ValueError("missing, symlink or too large")
            data = path.read_bytes()
            if can_save and sum(map(len, outputs.values())) + len(data) <= LIMIT:
                outputs[name] = data
            else:
                can_save = False
            inspect_file(name, data, spec, errors, warnings)
            if name.endswith(".py") and spec.get("ifc") is not None:
                receipt = home / ("ifc-" + script_digest(data, spec) + ".json")
                if not receipt.is_file():
                    warnings.append(
                        name
                        + " IFC not verified for current script/spec. Run py_check.py."
                    )
                else:
                    checks = json.loads(receipt.read_text())
                    errors.extend(checks["errors"])
                    warnings.extend(checks["warnings"])
        except Exception as exc:
            errors.append(f"{name}: {exc}")
    for item in contract.get("requirements", []):
        if not item.get("evidence"):
            warnings.append("unverified: " + item["rule"])
    state = home / "verified"
    status = "errors" if errors else "partial" if warnings else "checked"
    confirmed = contract.get("confirmed") is True
    if not confirmed:
        warnings.insert(0, "reconcile inferred contract with brief, set confirmed=true")
        if not errors:
            status = "partial"
    if (
        can_save
        and confirmed
        and not errors
        and all(
            not n.endswith(".py") or (v.get("ifc") and "{ifc}" in v.get("argv", []))
            for n, v in files.items()
        )
        and all(
            w.startswith(
                (
                    "unverified: ",
                    "near limit: ",
                    "sensitive: ",
                    "shared feed ",
                )
            )
            or " supports touch the runs they carry" in w
            or " flush contacts of routed parts " in w
            for w in warnings
        )
        and not state.exists()
    ):
        import hashlib

        with tempfile.TemporaryDirectory(dir=home) as tmp:
            snapshot = Path(tmp) / "snapshot"
            snapshot.mkdir()
            digests = {}
            for i, name in enumerate(sorted(files)):
                (snapshot / str(i)).write_bytes(outputs[name])
                if name.endswith(".py"):
                    receipt = home / (
                        "ifc-" + script_digest(outputs[name], files[name]) + ".json"
                    )
                    (snapshot / receipt.name).write_bytes(receipt.read_bytes())
                digests[name] = hashlib.sha256(outputs[name]).hexdigest()
            (snapshot / "contract").write_text(json.dumps(contract))
            (snapshot / "digests").write_text(json.dumps(digests))
            snapshot.rename(state)
        status = "saved_partial" if warnings else "saved"
    missing_check = any("IFC not verified" in w for w in warnings)
    if (
        stage == "final"
        and (errors or missing_check)
        and confirmed
        and state.is_dir()
        and json.loads((state / "contract").read_text()) == contract
    ):
        import hashlib

        digests = json.loads((state / "digests").read_text())
        backup = {n: (state / str(i)).read_bytes() for i, n in enumerate(sorted(files))}
        if any(
            hashlib.sha256(data).hexdigest() != digests.get(n)
            for n, data in backup.items()
        ):
            errors.insert(0, "snapshot damaged, restore skipped")
        else:
            # Stage all copies before replacing any destination.
            pending = []
            try:
                for name, data in backup.items():
                    path = Path(name)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with tempfile.NamedTemporaryFile(
                        dir=path.parent, delete=False
                    ) as f:
                        pending.append((Path(f.name), path))
                        f.write(data)
                for temp, path in pending:
                    os.replace(temp, path)
            finally:
                for temp, _ in pending:
                    temp.unlink(missing_ok=True)
            for receipt in state.glob("ifc-*.json"):
                (home / receipt.name).write_bytes(receipt.read_bytes())
            status = "restored"
    warnings.sort(
        key=lambda w: (
            w.startswith("unverified: "),
            w.startswith("sensitive: "),
        )
    )
    return {"status": status, "errors": errors[:15], "warnings": warnings[:10]}


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "check"
    contract = json.loads((HOME / "contract.json").read_text())
    result = freeze_inventory(contract) if stage == "freeze" else audit(contract, stage)
    for key in ("errors", "warnings"):
        if key in result:
            result[key] = [str(line)[:400] for line in result[key]]
    while len(json.dumps(result, ensure_ascii=False).encode()) > 3400:
        seq = max((result.get("warnings", []), result.get("errors", [])), key=len)
        if len(seq) <= 1:
            for field in ("errors", "warnings"):
                result[field] = [line[:100] for line in result.get(field, [])]
            break
        seq.pop()
    print(json.dumps(result, ensure_ascii=False))
