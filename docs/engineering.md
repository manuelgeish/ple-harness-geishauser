# Offline engineering verification

The task worker reconciles the inferred contract with the public brief. The supervisor passes diagnostics to the verifier and checks the final files. Use the existing task image libraries. Missing optional capabilities and unsupported shapes must be reported as unchecked.

## Routing

For an IFC output (or a Python output's nested `ifc` object), set `routing` to true. Map every flow segment GlobalId to its service in `networks`. Extract `terminals` independently from plan views and schedules before designing routes. Each terminal has `service`, `role` (feed or consumer), `point` (world XY or XYZ in mm), `reach` (mm), and `source` (drawing and locator). Feed proximity uses the nearest envelope of that service only. Every service needs a feed. Repeated coordinates across services require review. The proximity test uses axis-aligned bounding boxes and cannot prove port connectivity or the correctness of a drawing transcription.

For supported circular extrusions, use `outer_diameter_mm` keyed by GlobalId. The audit takes the largest applicable diameter from the actual solid, declared outside dimensions and explicit millimetre IFC properties. Recognized properties include BareOD_mm, InsulationThickness_mm, InsulatedOD_mm and JacketOD_mm. Use `padding` only for missing radial thickness. The connectivity screen uses actual solid axes and `joint_gap` independently of jacket clash checks. Nominal intrusions are flagged even below the tessellated screen tolerance. The additional mesh check is advisory and uses the exported solids. Inspect actual fittings and non-axis-aligned geometry separately.

## Numeric review

Use `checks` on calculation workbooks. A signed term contains a multiplier and one or more cell addresses or table columns. A table rule sums products by default and supports min/max reductions. Compare the recomputation with a separate `reported` cell. Use `atol` for arithmetic agreement. Supply `min` or `max` from the brief or a source cell.

For binding limits set `critical` to true and record the `source`. Supply justified `min_reserve` and `uncertainty` in the same units as the result. The required reserve uses the maximum of the specified minimum, uncertainty, arithmetic discrepancy and any configured stress band. A smaller margin fails the audit. Within the relative review band (default 1%), provide `review_evidence` from an independent computation or improve the design. This audit cannot independently establish the validity of the supplied assumptions or evidence. The checks do not change the official scoring rule.

Avoid multiple percentiles immediately before one temperature in a memo. Put the governing percentile, value, unit and determination together. Explain complementary quantiles separately. The text check covers Markdown, text and Word paragraphs.

## Verification

Run the offline suite from the repository root with `python -B -m unittest discover -s tests -p test_engineering.py`. The bridge test uses the harness WebSocket dependency. Full fixture coverage uses NumPy, IfcOpenShell, ezdxf and openpyxl. The suite needs no model access.
