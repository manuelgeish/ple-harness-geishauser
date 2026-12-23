"""Design-time orthogonal coordination helpers. World coordinates in mm."""

import math
from itertools import product

EPS = 1e-5


def jacket(bare, insulation, outside=0):
    if (
        not all(math.isfinite(x) and x >= 0 for x in (bare, insulation, outside))
        or not bare
    ):
        raise ValueError("invalid section")
    return max(bare + 2 * insulation, outside)


def segment(a, b, width, height=None):
    """Return centerline, axis and outer box. XY tray width, Z depth."""
    height = width if height is None else height
    if (
        len(a) != 3
        or len(b) != 3
        or not all(map(math.isfinite, (*a, *b, width, height)))
        or min(width, height) <= 0
    ):
        raise ValueError("invalid segment")
    axes = [k for k in range(3) if abs(a[k] - b[k]) > EPS]
    if len(axes) != 1:
        raise ValueError("expected a nonzero orthogonal segment")
    i = axes[0]
    pad = [width / 2, width / 2, height / 2]
    pad[i] = 0
    box = tuple(
        f(a[k], b[k]) + s * pad[k] for f, s in ((min, -1), (max, 1)) for k in range(3)
    )
    return {
        "a": tuple(a),
        "b": tuple(b),
        "axis": i,
        "box": box,
        "length": abs(a[i] - b[i]),
    }


def branch(main, tip, width, height=None):
    """Trim a perpendicular branch to a main's outer face. Split crosses into two."""
    i = main["axis"]
    p = list(main["a"])
    p[i] = tip[i]
    if not main["box"][i] <= tip[i] <= main["box"][i + 3]:
        raise ValueError("outside main span")
    j = segment(p, tip, width, height)["axis"]
    p[j] = main["box"][j + 3 if tip[j] > p[j] else j]
    if (tip[j] - p[j]) * (tip[j] - main["a"][j]) <= EPS:
        raise ValueError("tip inside main")
    return segment(p, tip, width, height)


def coverage(boxes, row):
    """Union clipped projections of longitudinal runs, never count a span twice."""
    i = row.get("axis", 0)
    lo, hi = row["span"]
    across, reach = row["across"], row["reach"]
    if (
        i not in (0, 1)
        or not all(map(math.isfinite, (lo, hi, across, reach)))
        or hi <= lo
        or reach < 0
    ):
        raise ValueError("invalid row")
    j = 1 - i
    intervals = []
    for b in boxes:
        if (
            b[i + 3] - b[i] <= b[j + 3] - b[j]
            or abs((b[j] + b[j + 3]) / 2 - across) > reach + EPS
        ):
            continue
        intervals.append((max(lo, b[i]), min(hi, b[i + 3])))
    end, total = lo, 0
    for a, b in sorted(intervals):
        total += max(0, b - max(end, a))
        end = max(end, b)
    return total / (hi - lo)


def distance(box, point):
    return math.sqrt(
        sum(max(box[i] - v, 0, v - box[i + 3]) ** 2 for i, v in enumerate(point))
    )


def spacing(a, b, stack=0, separation=0):
    """Signed clearances for stacked access and any-axis separation."""
    gaps = [max(a[i] - b[i + 3], b[i] - a[i + 3]) for i in range(3)]
    if max(gaps) < separation - EPS:
        return False
    return max(gaps[:2]) >= -EPS or gaps[2] >= stack - EPS


def audit(boxes, networks, components, spec, errors):
    """Use only the component nearest a valid feed for all service claims."""
    required = {s for row in spec.get("rows", []) for s in row.get("services", [])}
    for service in sorted(required | set(networks.values())):
        keys = [k for k, v in networks.items() if v == service and k in boxes]
        terminals = [t for t in spec.get("terminals", []) if t["service"] == service]
        feeds = [t for t in terminals if t["role"] == "feed"]
        if not keys or not feeds:
            errors.append(f"{service}: no mapped segments or feed")
            continue
        feed = feeds[0]
        d, k = min((distance(boxes[k], feed["point"]), k) for k in keys)
        if d > feed["reach"] + EPS:
            errors.append(f"{service}: no fed component")
            continue
        fed = [boxes[j] for j in keys if components[j] == components[k]]
        for t in terminals:
            if min(distance(b, t["point"]) for b in fed) > t["reach"] + EPS:
                errors.append(f"{service}: unreachable {t['role']} {t['point']}")
        for row in spec.get("rows", []):
            if service not in row.get("services", [service]):
                continue
            if not row.get("source") or not 0 < row["minimum"] <= 1:
                raise ValueError("row requires source and coverage fraction")
            fraction = coverage(fed, row)
            if fraction + 1e-9 < row["minimum"]:
                errors.append(
                    f"{service} row {row['name']} reachable coverage {fraction:.3%} below {row['minimum']:.3%}"
                )
    for rule in spec.get("clearances", []):
        s, t = rule["services"]
        stack, sep = rule.get("stack", 0), rule.get("separation", 0)
        if not all(math.isfinite(x) and x >= 0 for x in (stack, sep)) or not {
            s,
            t,
        } <= set(networks.values()):
            raise ValueError("invalid clearance rule")
        for a in boxes:
            if networks.get(a) != s:
                continue
            for b in boxes:
                if (
                    networks.get(b) == t
                    and (s != t or a < b)
                    and not spacing(boxes[a], boxes[b], stack, sep)
                ):
                    errors.append(f"clearance {s}/{t}: {a} x {b}")


def headers(rows, parity):
    """Greedy adjacent pairs in common corridors, or individual rows."""
    i = 0
    while i < len(rows):
        r = rows[i]
        y = r["across"]
        if parity is not None and i % 2 == parity and i + 1 < len(rows):
            q = rows[i + 1]
            low = max(t["across"] - t["reach"] for t in (r, q))
            high = min(t["across"] + t["reach"] for t in (r, q))
            if low <= high:
                y = (low + high) / 2
                i += 1
        yield y
        i += 1


def plan(
    rows,
    feed,
    spines,
    levels,
    width,
    *,
    height=None,
    shifts=(0,),
    obstacles=(),
    consumers=(),
    bounds=None,
    stack=0,
    separation=0,
    limit=500,
    pairings=(0, 1, None),
):
    """Shortest feasible single-service comb among bounded XY/Z repairs.
    Feed XY. Rows along X. Supply other service boxes as obstacles.
    Consumers are (point,reach) pairs. Add perimeter headers as extra rows.
    """
    rows = sorted(rows, key=lambda r: r["across"])
    if not rows or len(feed) != 2 or not all(map(math.isfinite, feed)) or limit < 1:
        raise ValueError("need rows, XY feed and a positive budget")
    for row in rows:
        coverage([], row)
        if row.get("axis", 0) != 0 or not 0 < row["minimum"] <= 1:
            raise ValueError("plan expects X rows and positive coverage fractions")
    obstacles = list(obstacles)
    consumers = list(consumers)
    for point, _ in consumers:
        if len(point) not in (2, 3) or not all(map(math.isfinite, point)):
            raise ValueError("invalid consumer")
    for box in obstacles + ([bounds] if bounds is not None else []):
        if (
            len(box) != 6
            or not all(map(math.isfinite, box))
            or any(box[i] >= box[i + 3] for i in range(3))
        ):
            raise ValueError("invalid obstacle or bounds")
    if not all(
        math.isfinite(v) and v >= 0
        for v in (stack, separation, *(r for _, r in consumers))
    ):
        raise ValueError("invalid distances")
    left = min(r["span"][0] for r in rows)
    right = max(r["span"][1] for r in rows)
    best = None
    for n, (offset, z, x, parity) in enumerate(
        product(shifts, levels, spines, pairings)
    ):
        if n >= limit:
            break
        ys = {y + offset for y in headers(rows, parity)}
        low = min(*ys, feed[1]) - width / 2
        high = max(*ys, feed[1]) + width / 2
        trunk = segment((x, low, z), (x, high, z), width, height)
        tips = {
            (end, y, z)
            for y in ys
            for end in (left, right)
            if (end == left and end < x - width / 2)
            or (end == right and end > x + width / 2)
        }
        if abs(feed[0] - x) > width / 2:
            tips.add((*feed, z))
        # Merge a feed and header on the same ray before trimming.
        rays = {}
        for tip in sorted(tips):
            key = (tip[1], tip[0] > x)
            if key not in rays or abs(tip[0] - x) > abs(rays[key][0] - x):
                rays[key] = tip
        parts = [trunk] + [branch(trunk, t, width, height) for t in rays.values()]
        if ys == {feed[1]}:
            # One corridor through the feed needs no tee or short dummy trunk.
            parts = [
                segment(
                    (min(left, feed[0]), feed[1], z),
                    (max(right, feed[0]), feed[1], z),
                    width,
                    height,
                )
            ]
        length = sum(p["length"] for p in parts)
        if best and length >= best["length"]:
            continue
        boxes = [p["box"] for p in parts]
        if bounds and any(
            b[i] < bounds[i] - EPS or b[i + 3] > bounds[i + 3] + EPS
            for b in boxes
            for i in range(3)
        ):
            continue
        if any(not spacing(a, b) for i, a in enumerate(boxes) for b in boxes[:i]):
            continue
        if any(not spacing(a, b, stack, separation) for a in boxes for b in obstacles):
            continue
        if any(min(distance(b, p) for b in boxes) > r + EPS for p, r in consumers):
            continue
        fractions = [
            coverage([p["box"] for p in parts if p["axis"] == 0], r) for r in rows
        ]
        if any(f + 1e-9 < r["minimum"] for f, r in zip(fractions, rows)):
            continue
        best = {
            "length": length,
            "parts": parts,
            "coverage": fractions,
            "spine": x,
            "level": z,
            "shift": offset,
        }
    return best


def repair_joint(main, run, width, height=None):
    """Rebuild the near end of a declared joint. Reject ambiguous crossing runs."""
    i = run["axis"]
    p, q = run["a"], run["b"]
    if i == main["axis"]:
        if any(abs(p[j] - main["a"][j]) > EPS for j in range(3) if j != i):
            raise ValueError("parallel offset axes")
        start = list(p)
        if (
            max(p[i], q[i]) > main["box"][i + 3]
            and min(p[i], q[i]) >= main["box"][i] - EPS
        ):
            start[i] = main["box"][i + 3]
            return segment(start, max((p, q), key=lambda a: a[i]), width, height)
        if (
            min(p[i], q[i]) < main["box"][i]
            and max(p[i], q[i]) <= main["box"][i + 3] + EPS
        ):
            start[i] = main["box"][i]
            return segment(start, min((p, q), key=lambda a: a[i]), width, height)
        raise ValueError("ambiguous straight continuation")
    center = main["a"][i]
    if (p[i] - center) * (q[i] - center) < -EPS:
        raise ValueError("split crossing into two branches")
    return branch(main, max((p, q), key=lambda a: abs(a[i] - center)), width, height)


def coordinate(services, clearances=(), budget=300):
    """Bounded joint search over per-service plan arguments and allowed tiers.
    Keep the best complete layout. No partial result on exhaustion.
    """
    if not services or budget < 1:
        raise ValueError("empty service search")
    rules = list(clearances)
    for rule in rules:
        if (
            len(set(rule["services"])) != 2
            or not set(rule["services"]) <= services.keys()
        ):
            raise ValueError("expected two distinct known services")
        if not all(
            math.isfinite(rule.get(k, 0)) and rule.get(k, 0) >= 0
            for k in ("stack", "separation")
        ):
            raise ValueError("invalid clearance")
    best = None
    available = {}
    for name, args in services.items():
        choices = []
        for i, (z, x, shift, pairing) in enumerate(
            product(
                args["levels"],
                args["spines"],
                args.get("shifts", (0,)),
                args.get("pairings", (0, 1, None)),
            )
        ):
            if i >= budget:
                break
            candidate = plan(
                **{
                    **args,
                    "levels": [z],
                    "spines": [x],
                    "shifts": [shift],
                    "pairings": [pairing],
                }
            )
            if candidate and candidate["parts"] not in [c["parts"] for c in choices]:
                choices.append(candidate)
        if not choices:
            return None
        available[name] = sorted(choices, key=lambda c: c["length"])
    order = sorted(available, key=lambda s: len(available[s]))
    remaining = budget

    def visit(layout, length):
        nonlocal best, remaining
        if len(layout) == len(order):
            best = {"length": length, "services": layout}
            return
        name = order[len(layout)]
        for c in available[name]:
            total = length + c["length"]
            if remaining <= 0 or (best and total >= best["length"]):
                break
            remaining -= 1
            for other, previous in layout.items():
                relevant = [
                    rule for rule in rules if set(rule["services"]) == {name, other}
                ]
                stack = max((rule.get("stack", 0) for rule in relevant), default=0)
                sep = max((rule.get("separation", 0) for rule in relevant), default=0)
                if any(
                    not spacing(a["box"], b["box"], stack, sep)
                    for a in c["parts"]
                    for b in previous["parts"]
                ):
                    break
            else:
                visit({**layout, name: c}, total)

    visit({}, 0)
    return best
