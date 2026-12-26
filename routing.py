"""Design-time orthogonal coordination helpers. World coordinates in mm."""

import math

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


def corridor_profiles(rows, lateral, *, entry_reach=0, returns=()):
    """Generate nested and parallel corridor options for adjacent pairs.
    lateral is a centreline shift, e.g. half the required distance between axes.
    """
    if not all(math.isfinite(v) and v >= 0 for v in (lateral, entry_reach)):
        raise ValueError("invalid corridor distances")
    ordered = sorted(rows, key=lambda r: r["across"])
    count = len(list(headers(ordered, 0)))
    options = [{}]
    for sign in (-1, 1):
        d = sign * lateral
        shift = sign * min(entry_reach, lateral)
        for offsets in ([d] * count, [d * (-1) ** i for i in range(count)]):
            base = {
                "offsets": offsets,
                "entry_shift": shift,
                "entry_reach": entry_reach,
            }
            if base not in options:
                options.append(base)
            if count == 2:
                for x in returns:
                    for reverse in (False, True):
                        options.append({**base, "return_x": x, "reverse": reverse})
    return options


def _layout(rows, feed, x, z, width, height, offset, parity, profile):
    """Build a comb or a folded pair of headers, fed on either side."""
    reach = profile.get("entry_reach", 0)
    if not math.isfinite(reach) or reach < 0:
        raise ValueError("invalid entry reach")
    entry = feed[1] + profile.get("entry_shift", 0)
    if abs(entry - feed[1]) > profile.get("entry_reach", 0):
        return []
    left = min(r["span"][0] for r in rows)
    right = max(r["span"][1] for r in rows)
    ys = sorted(set(headers(rows, parity)))
    shifts = profile.get("offsets", [0] * len(ys))
    spans = profile.get("spans", [(left, right)] * len(ys))
    if len(ys) != len(shifts) or len(ys) != len(spans):
        return []
    runs = [(y + offset + d, *span) for y, d, span in zip(ys, shifts, spans)]
    if any(a >= b for _, a, b in runs):
        raise ValueError("invalid header extent")
    half = width / 2
    folded = profile.get("return_x")
    extra = []
    if folded is not None:
        if len(runs) != 2 or abs(folded - x) <= width + EPS:
            return []
        first, second = runs[:: -1 if profile.get("reverse") else 1]
        y, u, v = first
        y2, u2, v2 = second
        if abs(y2 - y) <= width:
            return []
        far = segment(
            (folded, min(y, y2) - half, z),
            (folded, max(y, y2) + half, z),
            width,
            height,
        )
        stop = u2 if folded > x else v2
        if (folded - stop) * (folded - x) <= 0 or abs(folded - stop) <= half + EPS:
            return []
        extra = [far, branch(far, (stop, y2, z), width, height)]
        end = folded - half if folded > x else folded + half
        runs = [(y, min(x, end), max(x, end))]
    if not extra and all(y == entry for y, _, _ in runs):
        return [
            segment(
                (min(feed[0], *(u for _, u, _ in runs)), entry, z),
                (max(feed[0], *(v for _, _, v in runs)), entry, z),
                width,
                height,
            )
        ]
    low = min(entry, *(y for y, _, _ in runs)) - half
    high = max(entry, *(y for y, _, _ in runs)) + half
    trunk = segment((x, low, z), (x, high, z), width, height)
    tips = [(feed[0], entry, z)]
    for y, u, v in runs:
        if u < x - half:
            tips.append((u, y, z))
        if v > x + half:
            tips.append((v, y, z))
    rays = {}
    for tip in sorted(tips):
        key = tip[1], tip[0] > x
        if abs(tip[0] - x) > half + EPS and (
            key not in rays or abs(tip[0] - x) > abs(rays[key][0] - x)
        ):
            rays[key] = tip
    return [trunk] + [branch(trunk, t, width, height) for t in rays.values()] + extra


def _sample(options, limit):
    """Spread a finite budget across the product without materializing it."""
    pools = [tuple(pool) for pool in options]
    size = math.prod(map(len, pools))
    for k in range(min(limit, size)):
        index = k * (size - 1) // max(1, min(limit, size) - 1)
        selection = []
        for pool in reversed(pools):
            index, i = divmod(index, len(pool))
            selection.append(pool[i])
        yield tuple(reversed(selection))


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
    profiles=({},),
    pairings=(0, 1, None),
):
    """Shortest feasible single-service layout among bounded XY/Z repairs.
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
    best = None
    for offset, z, x, parity, profile in _sample(
        (shifts, levels, spines, pairings, profiles), limit
    ):
        parts = _layout(rows, feed, x, z, width, height, offset, parity, profile)
        if not parts:
            continue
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
            "profile": profile,
        }
    return best


def trim(run, gap=1.0):
    """Shorten a run at both ends, so that it does not touch what it connects."""
    i, sign = run["axis"], 1 if run["b"][run["axis"]] > run["a"][run["axis"]] else -1
    if not math.isfinite(gap) or gap < 0 or run["length"] <= 2 * gap + EPS:
        raise ValueError("run too short for this gap")
    a, b, box = list(run["a"]), list(run["b"]), list(run["box"])
    a[i] += sign * gap
    b[i] -= sign * gap
    box[i] += gap
    box[i + 3] -= gap
    length = run["length"] - 2 * gap
    return {"a": tuple(a), "b": tuple(b), "axis": i, "box": tuple(box), "length": length}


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


def coordinate(services, clearances=(), budget=300, *, review=None, seconds=30):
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
    import time

    deadline = time.monotonic() + seconds
    best = None
    available = {}
    for name, args in services.items():
        choices = []
        keys = ("levels", "spines", "shifts", "pairings", "profiles")
        options = [
            args["levels"],
            args["spines"],
            args.get("shifts", (0,)),
            args.get("pairings", (0, 1, None)),
            args.get("profiles", ({},)),
        ]
        for selection in _sample(options, budget):
            if time.monotonic() >= deadline:
                return None
            candidate = plan(**{**args, **{k: [v] for k, v in zip(keys, selection)}})
            if candidate and all(candidate["parts"] != c["parts"] for c in choices):
                choices.append(candidate)
        if not choices:
            return None
        available[name] = sorted(choices, key=lambda c: c["length"])
    order = sorted(available, key=lambda s: len(available[s]))
    # Best-first expansion by total length. Expand neighbors even on conflict.
    import heapq

    base = (0,) * len(order)

    def cost(idx):
        return sum(available[n][i]["length"] for n, i in zip(order, idx))

    heap = [(cost(base), base)]
    seen = {base}

    def compatible(layout):
        for i, name in enumerate(order):
            for other in order[:i]:
                relevant = [r for r in rules if set(r["services"]) == {name, other}]
                stack = max((r.get("stack", 0) for r in relevant), default=0)
                sep = max((r.get("separation", 0) for r in relevant), default=0)
                if any(
                    not spacing(a["box"], b["box"], stack, sep)
                    for a in layout[name]["parts"]
                    for b in layout[other]["parts"]
                ):
                    return False
        return True

    while heap and budget >= len(order) and time.monotonic() < deadline:
        total, idx = heapq.heappop(heap)
        budget -= len(order)
        layout = {n: available[n][i] for n, i in zip(order, idx)}
        if compatible(layout):
            penalties = tuple(review(layout)) if review else ()
            if all(math.isfinite(x) and x >= 0 for x in penalties):
                rank = (*penalties, total)
                if best is None or rank < best["rank"]:
                    best = {"length": total, "services": layout, "rank": rank}
                if not any(penalties):
                    break
        for i, name in enumerate(order):
            if idx[i] + 1 < len(available[name]):
                nxt = idx[:i] + (idx[i] + 1,) + idx[i + 1 :]
                if nxt not in seen:
                    seen.add(nxt)
                    heapq.heappush(heap, (cost(nxt), nxt))
    return best
