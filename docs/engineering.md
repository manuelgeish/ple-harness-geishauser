# Offline engineering verification

The task worker reconciles the inferred contract with the public brief. The supervisor passes diagnostics to the verifier and checks the final files. Use the existing task image libraries. Missing optional capabilities and unsupported shapes must be reported as unchecked.

## Routing

For an IFC output (or a Python output's nested `ifc` object), set `routing` to true. Map every flow segment and flow fitting GlobalId to its service in `networks`. Extract `terminals` independently from plan views and schedules before designing routes. Each terminal has `service`, `role` (feed or consumer), `point` (world XY or XYZ in mm), `reach` (mm), and `source` (drawing and locator). Feed proximity uses the nearest envelope of that service only. Every service needs a feed. Repeated coordinates across services require review. The proximity test uses axis-aligned bounding boxes and cannot prove port connectivity or the correctness of a drawing transcription.

For supported circular extrusions, use `outer_diameter_mm` keyed by GlobalId. The audit takes the largest applicable diameter from the actual solid, declared outside dimensions and explicit millimetre IFC properties. Recognized properties include BareOD_mm, InsulationThickness_mm, InsulatedOD_mm and JacketOD_mm. Use `padding` only for missing radial thickness. The connectivity screen uses actual solid axes and `joint_gap` independently of jacket clash checks. Nominal intrusions are flagged even below the tessellated screen tolerance. Reopened flow segments and fittings are screened against represented elements with both mesh intersection and collision queries. Unresolved hits, skipped solids and missing service labels fail the local audit. Full eight-corner blocks with matching volume have an independent overlap test. Contacts with a 0 mm gap between a routed part and any other solid, or between equipment and structure, are errors, because mesh checkers can count them as clashes. Contacts of parts named as support or hanger are only warnings. Leave about 1 mm (`routing.trim`). Parts of one service up to `joint_gap` apart (default 3 mm) count as connected. Put an intended contact in `allowed`, or set `joint_gap` to 0 if the brief demands touching ends. An allowed AABB pair does not suppress these checks. Inspect actual fittings and non-axis-aligned geometry separately.

### Orthogonal layout search

Import routing from the temporary helper directory at design time. Keep final generators self-contained. All distances use mm. Derive levels, entry sides, clearance values and independent consumer inventories from the current drawings. Never infer them from scores.

```python
import routing
rows = [dict(name=str(y), span=[200, 3200], across=y, reach=550,
             minimum=.85, source="example plan") for y in (500, 1400)]
shared = dict(rows=rows, feed=(0, 950), spines=[100, 1600, 3400],
              levels=[-400, 3100], shifts=[0, 75, -75], obstacles=[],
              bounds=(-100, 0, -600, 3600, 2000, 3400))
services = {"tray": dict(shared, width=200, height=70),
            "supply": dict(shared, width=routing.jacket(80, 20, 125),
                           consumers=[((3000, 950), 100)])}
rules = [{"services":["tray","supply"], "stack":200}]
layout = routing.coordinate(services, rules)
```

Each service takes routing.plan arguments. Compare individual rows and alternative adjacent pairs using the common reach interval. Try different trunk X positions, elevations and lateral shifts. Each candidate occupies one approved tier per network. The joint search combines tiers across networks and rejects cross-service conflicts. The budget limits options per service and partial combinations. None means no complete layout found within these choices. It does not prove infeasibility. Use engineering.route for local 3D detours and recheck all modified layouts. Explicitly model perimeter runs, supports, risers and fittings. The comb planner uses X rows and full outer sizes. Transpose XY for Y rows. AABB obstacles are conservative.

Use segment(a,b,width,height) for a straight run, branch(main,tip,width,height) for a perpendicular takeoff and repair_joint(main,run,width,height) for a declared joint. Use the far end of each arm as the tip, two branches for a cross and the main end for an elbow. These return cutback geometry for coordination. Provide physical connections separately. Outer tangency alone cannot establish flow through a bare pipe or validate a fitting.

For the reopened IFC supply rows as above, require_rows=true, consumer_counts by service, and clearances as in rules. Row axis defaults to X (0), Y is 1. Optional services scopes each row. Clearances accept stack for vertically stacked runs and separation for a gap on any axis. Only the component nearest the first feed contributes to reach and clipped interval union. Other feeds must reach the same component. The row check infers longitudinal runs from the longer horizontal box extent. Inspect short pieces, nonrectangular obstacles and vertical runs separately. The contract still depends on the worker extracting every required row and terminal.

## Numeric review

Use `checks` on calculation workbooks. A signed term contains a multiplier and one or more cell addresses or table columns. A table rule sums products by default and supports min/max reductions. Compare the recomputation with a separate `reported` cell. Use `atol` for arithmetic agreement. Supply `min` or `max` from the brief or a source cell.

For binding limits set `critical` to true and record the `source`. Supply justified `min_reserve` and `uncertainty` in the same units as the result. The required reserve uses the maximum of the specified minimum, uncertainty, arithmetic discrepancy and any configured stress band. A smaller margin fails the audit. Within the relative review band (default 1%), provide `review_evidence` from an independent computation or improve the design. This audit cannot independently establish the validity of the supplied assumptions or evidence. The checks do not change the official scoring rule.

Avoid multiple percentiles immediately before one temperature in a memo. Put the governing percentile, value, unit and determination together. Explain complementary quantiles separately. The text check covers Markdown, text and Word paragraphs.

## Verification

Run the offline suite from the repository root with `python -B -m unittest discover -s tests`. The bridge test uses the harness WebSocket dependency. Full fixture coverage uses NumPy, IfcOpenShell, ezdxf and openpyxl. The suite needs no model access.

## Routing and file verification update

For a scripted routing output with require_inventory, fill in ifc.inventory independently from drawings. Include source, services (list), feeds (service to source XY), row_count, consumer_counts and elements. Each element rule specifies class and count, optional where mapping of IFC attributes to values, and optional psets mapping group names to required property names. For conflicting notes supply notes with name, sources mapping sheet to numeric value, optional tolerance and documented resolution. Review each source before running the following once in the helper directory using the task working directory as cwd.

```sh
python3 "$helper/engineering.py" freeze
```

This saves the source inventory, rows, consumer_counts, terminals and clearances alongside the contract. Keep these fields constant and add actual network GlobalIds afterward. If transcription was wrong, preserve the old drawing-inventory.json as a dated revision and document the correction before freezing again. The tool checks transcriptions and cannot read plan symbols by itself. For validate_ifc the checks include millimetre IFC4, EXPRESS rules, unique root IDs, spatial aggregates and a second export under a different hash seed. The STEP DATA comparison is strict and can flag harmless serialization changes. The script test uses the same working directory as the task. Avoid side effects. An unchanged script and spec reuse the current receipt. A changed IFC script with final time available receives a bounded recheck. For the same confirmed contract a saved checked script can be restored on final errors or a missing receipt. Contracts with changed specifications require fresh review.

For orthogonal services add profiles to plan or the per-service arguments of coordinate. Each profile may contain offsets and spans aligned to the sorted headers, entry_shift within documented entry_reach, and return_x for a second trunk joining two headers. Reverse the folded direction with reverse=true. Specify source feeds separately from any permitted lateral offset. Use corridor_profiles(rows,lateral,entry_reach=allowed,returns=opposite_spines) for automatic alternatives. An offset on each of two paths of opposite sign can provide the necessary horizontal clearance. Check all segment pairs. The search samples across the input product, then expands complete combinations by length up to the work and time budgets. An optional review(layout) returns a fixed-length tuple of nonnegative penalties, lowest first, ahead of length. Use non-finite penalties for rejection. Length refers to cutback runs and excludes physical fitting lengths.

ZIP specs support exact=true, one_of (lists of mutually exclusive alternative members) and groups (member glob to count). Replace inferred null counts with counts from source documents. Reconcile heuristic sheet names and columns with the actual template. Run all offline checks using python -B -m unittest discover -s tests.
