# Geometry audit requests

The CLI uses Python 3.11+ and its standard library. Set `--freecad-python` to a
compatible Python executable that imports the native FreeCAD modules, or run the
CLI using that Python. Configure the module import path as required by the local
FreeCAD build. The CLI inherits it. Installation leaves native tools optional.

Run from the packaged plugin root with a native runtime available.

```sh
python3 scripts/geometry.py doctor --freecad-python /path/to/python
python3 scripts/geometry.py audit examples/mesh-audit.json --output triangle-audit --freecad-python /path/to/python
python3 scripts/geometry.py install-agent --root /path/to/project
```

`doctor` reports which FreeCAD routes can load their modules. Optional Instant
Meshes reporting just identifies an executable on `PATH`. The audit can report
native errors for a loaded module or model. `install-agent` writes the packaged
role under the selected project's `.codex/agents/`. It accepts the exact same
definition if present and refuses conflicts.

## Request fields

See the [JSON Schema](geometry-request.schema.json) and [example request](../examples/mesh-audit.json).
The CLI additionally checks source files and operation-specific rules.

| Field | Accepted values |
| --- | --- |
| `schema_version` | `1` |
| `source` | File path relative to the request file, or absolute |
| `kind` | `mesh` for STL, OBJ or FCStd mesh objects. `brep` for BREP, BRP, STEP, STP or FCStd shape objects. `sketch` for FCStd sketches. |
| `units` | `mm`. STL and OBJ coordinates are interpreted as supplied. Convert coordinates first if the source uses another unit. STEP units are interpreted by the native importer. |
| `objects` | Required for FCStd, omitted for standalone formats. A list of unique internal FreeCAD object names. Select final objects explicitly and use one object for a repair. |
| `bop_check` | Boolean, `brep` only. Defaults to `false`. Set `true` to include native BOP checks. |
| `sketch_coincidence_mm` and `sketch_search_mm` | Required for `sketch`. Finite positive millimetre lengths with search radius greater than coincidence tolerance. |
| `repair` | Omit for read-only audit. Otherwise provide exactly one operation and its required parameters. |

## Named repairs

| `operation` | Additional fields and scope |
| --- | --- |
| `mesh-remove-duplicate-facets` | No parameters. FreeCAD removes duplicate facets on a native mesh copy. Exports one STL candidate. |
| `mesh-harmonize-normals` | No parameters. FreeCAD harmonizes facet winding on a native mesh copy. Review the absolute orientation separately where it matters. Exports one STL candidate. |
| `brep-fix` | `min_tolerance_mm`, `precision_mm` and `max_tolerance_mm`, ascending and finite positive. FreeCAD applies OpenCASCADE shape fixing to a copy. The candidate must pass requested kernel checks and the maximum subshape tolerance. Exports one BREP shape. |
| `sketch-coincide` | `endpoints` contains two `[geometry_index, position]` pairs from the gap report and `max_move_mm` limits motion at all sketch endpoints. Geometry indices start at zero. Position `1` is start and `2` is end. Applies one native Coincident constraint to a straight-line sketch without construction geometry or external sketch references. Saves a candidate from a self-contained FCStd source with only the target sketch recomputed. |

Mesh and BREP candidates are geometry exports. Re-audit downstream CAD features,
assembly placements, linked documents, and metadata in their owning models when
they matter. The BREP tolerance bound limits tolerances in the kernel's candidate.
Check physical dimensions independently.

Before opening a sketch repair source in FreeCAD, the CLI inspects its saved
`Document.xml`. External links with a file path and populated
`App::PropertyFile` paths block repair. The resulting `result.json` records the
reason and confirms source bytes. Same-document links and files embedded in the
archive are permitted. Read-only audits can still inspect selected objects in
linked documents. Review dependencies encoded by custom workbenches separately.
[FreeCAD link serialization](https://github.com/FreeCAD/FreeCAD/blob/0.20.2/src/App/PropertyLinks.cpp#L3255-L3293) · [FreeCAD file property](https://github.com/FreeCAD/FreeCAD/blob/0.20.2/src/App/PropertyFile.cpp#L569-L579)

## Results

`--output` must name a new directory with an existing parent. `result.json`
records the source and SHA-256, source verification after execution, tool
versions, request parameters, before and after observations, failures, unresolved
checks, and the relative path and SHA-256 of any written candidate. Standalone
input measurements appear under `$file`; document measurements use object names.
Mesh and BREP `after` observations use the exported candidate reloaded by
FreeCAD. Sketch `after` observations use the recomputed in-memory candidate.
`repair.outcome` reports `candidate_written` or `withheld`. For BREP repairs,
`repair.native_fix_valid` records the three-argument native fixer's validity
result before export. A valid shape may pass without requiring a change.
When a candidate fails a post-export check, its `after` observations remain
in the result with the failure and no artifact.

Exit `0` and `completed` mean the requested native invocation ran. An observation
such as an open mesh or zero solids can still call for engineering action. Exit
`1` records failed or unavailable native work. Exit `2` indicates invalid
request, output location or installer conflict. An open or unsupported profile,
an unavailable check or any partial report remains unresolved as appropriate.

A B-rep object can be a valid face or wire with `solid_count: 0`. For compounds,
read selected-object shape validity, `solid_count`, `solids_closed`, and the
geometry check together. A compound may include faces as well as closed solids.
The reported volume sums contained solids and does not measure assembly overlap.

Sketch gap search covers line segments and circular arcs. It ignores construction
geometry and uses supported non-construction endpoints in sketch-local space.
Full circles have no open endpoints. Unjoined endpoints may be intentional.
Nearby pairs express proximity only and can be ambiguous.

The straight-line audit reports `duplicate_line_pairs` when paired endpoints
match in either direction within `sketch_coincidence_mm`. It reports
`collinear_line_overlaps` for other pairs whose endpoints are within that same
distance of each other's supporting lines and whose projected overlap exceeds
that distance. Geometry indices are zero-based. `overlap_mm` is measured along
the lower-indexed line. Segments at or below that length tolerance are recorded
as `short_line_indices` and excluded from line-pair classification. The line
audit also excludes construction geometry. Review unsupported curves, other
intersections, external geometry and overall profile intent manually.
