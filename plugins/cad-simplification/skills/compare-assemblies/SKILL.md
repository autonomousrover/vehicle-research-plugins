---
name: compare-assemblies
description: Use when evaluating whether an intermediate mounting or connection layer would simplify a CAD assembly, wiring layout, installation or service removal.
---

# Compare assembly alternatives

Resolve `PLUGIN_ROOT` two levels above this folder. Read the
[comparison contract](../../references/comparison-contract.md) before preparing
inputs. For native candidate construction and common geometry checks, read
[the FreeCAD procedure](../../references/freecad-comparison.md).

1. Select one bounded assembly. Preserve its source revision, model hash, BOM,
   interfaces and known failures. Define engineering objectives and allowable
   regressions before comparing. Display triangles and drawn bodies describe
   representation complexity; measure physical assembly and wiring separately.
2. Propose an intermediate mounting or connection layer. A connector panel,
   junction PCB, tray, direct mounting or miniature rail can be candidates.
   Choose by actual interfaces and space, not a preference for one component.
   Identify each connection's electrical/protocol requirements.
3. Build a separate candidate. The packaged `layer_proxy.py` creates an explicit
   conceptual box in a copy of an FCStd baseline. Specify origin and dimensions
   in millimeters; include wire bends and service/tool envelopes separately.
   A proxy hides unresolved construction until hardware and interfaces are
   specified. Account for all added connectors, terminals, wire segments,
   brackets, fasteners, strain relief and assembly/removal steps.
4. Run the same native geometry checks on baseline and candidate, using
   `cad-topology:check-geometry` when available. Record actual results and
   evidence references. Missing native tools or a deferred check remain unknown.
   Verify functional and electrical equivalence and the required physical gates.
5. Fill the comparison manifest and run:

   ```sh
   python3 "$PLUGIN_ROOT/scripts/compare.py" compare comparison.json --output comparison-run-01
   ```

   Inspect `report.json` and `report.md`. The calculator checks source model
   hashes, supplied evidence claims, engineering deltas and explicit regression
   budgets. It does not open CAD, verify external evidence or establish physical
   qualification. Return `keep-baseline`, `develop-alternative`, or
   `insufficient-evidence`, with the unknowns and next discriminating check.
   Retaining a baseline is not a declaration that it is safe or complete.

Before expensive CAD, mesh processing, export, downloads or full builds, use
`research-workflow:job-dispatch` on the executing host with its shared state.
If unavailable, identify that prerequisite and prepare the request without
launching the heavy operation. Preserve denied admission and live job handles.
Keep source hashes, versions, parameters, results and failed evidence in the
owning research workflow. Promote an alternative only within the user's
authorized design-change scope and applicable acceptance gates.

The [specialist agent](../../agents/assembly_simplification_specialist.toml) is
a distribution asset. Install it only into a requested project:

```sh
python3 "$PLUGIN_ROOT/scripts/compare.py" install-agent --root /absolute/project
```

Existing definitions are preserved. Plugin installation starts no jobs and
does not change client setup, publish research, schedule work or refresh MCP.
