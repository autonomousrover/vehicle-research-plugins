# Native alternative construction and common checks

## A conceptual layer is a question, not a hidden assembly

First specify an interface map and a millimeter envelope with an origin in the
baseline coordinate frame. A rail, board or connector panel needs its whole
installation envelope. For example, DIN-15 describes the rail profile, not the
terminal block, wire bend, end-stop and tool-access dimensions. Read the actual
part drawings; [WAGO's miniature terminal overview](https://www.wago.com/global/products/electrical-interconnections/discover-rail-mount-terminal-blocks/miniature-rail-mount-terminal-blocks)
also describes direct plate mounting options.

Create a request such as:

```json
{"id":"tray_interface","origin_mm":[15,0,0],"size_mm":[3,10,5]}
```

These values illustrate the schema, not a proposed crawler part. The helper
accepts a native FCStd baseline and creates a new directory containing a copied
document plus an actual parametric `Part::Box`, with its status recorded as
conceptual. It never changes the original or implies that the box supplies
electrical connections. Refine the candidate with actual hardware and routed
wires before producing a complete comparison.

The generic helper supports self-contained FCStd files only. It checks
`Document.xml` (up to 8 MiB) for external document links and unembedded file
dependencies before copying. Linked assemblies require the owning project's
builder to preserve/rebase dependencies, or a separately verified self-contained
model. It recomputes only the new box and reopens the saved candidate to check
its baseline object inventory and new shape. This is a bounded construction
check, not functional or physical acceptance.

## Admission and runtime

Resolve the installed research-workflow plugin and read its `job-dispatch`
skill. Run admission on the executing host; honor the same policy and default
shared state for both `check` and `run`. Keep the source revision, input hashes,
command, output, budgets, checkpoint and acceptance with the job request.
For a host with an already installed FreeCAD Python runtime:

```sh
python3 "$RESEARCH_PLUGIN/scripts/job_dispatch.py" check --workspace "$PROJECT"
python3 "$RESEARCH_PLUGIN/scripts/job_dispatch.py" run --workspace "$PROJECT" \
  --job-id layer-proxy-01 -- "$FREECAD_PYTHON" \
  "$PLUGIN_ROOT/scripts/layer_proxy.py" --baseline "$BASELINE_FCSTD" \
  --layer "$LAYER_JSON" --output "$NEW_CANDIDATE_DIRECTORY"
```

`FREECAD_PYTHON` means a Python interpreter that can import `FreeCAD` and `Part`.
It is not necessarily the `FreeCADCmd` executable. Package/runtime paths vary by
platform; inspect the installed build instead of guessing paths. Heavy dependency
installation is separately admitted work. Missing runtime means no native result.

## Reuse topology checks

If cad-topology is installed, use its `check-geometry` skill and packaged
`scripts/geometry.py` on both models. For native FCStd, select explicit final
object names to avoid counting intermediate feature history twice:

```json
{"schema_version":1,"source":"candidate.FCStd","kind":"brep","units":"mm","objects":["Controller","tray_interface"],"bop_check":true}
```

Wrap each `geometry.py audit REQUEST.json --output NEW_DIRECTORY` in the same
dispatcher procedure. Inspect the native results rather than interpreting a
successful script exit as a passed assembly. Compare equivalent object scopes;
the candidate adds the layer, it does not omit baseline components. If the
topology plugin is absent, retain pending checks or use the equivalent native
FreeCAD tools with recorded parameters and results.

Native shape validity is one gate. Evaluate inter-part interference, wire bend
radii, connector insertion, tool access and service extraction separately.
Do not interpret the layer's own valid box shape as evidence that it fits.
Use FreeCAD's [Part CheckGeometry](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Part_CheckGeometry.md)
and keep existing continuous-clearance procedures where required.

Record the candidate's complete hardware accounting and native evidence in the
[comparison contract](comparison-contract.md). The calculator's JSON/Markdown
decision report explicitly retains unknown gates and limits its claim to the
reviewed supplied inputs.
