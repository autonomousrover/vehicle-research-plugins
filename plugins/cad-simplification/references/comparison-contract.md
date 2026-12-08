# Assembly comparison contract, version 1

Use Python 3.11+. All calculator code is standard-library only. Native FreeCAD
is needed only for candidate construction and geometry validation. The
[conceptual example](../examples/comparison.json) is runnable and deliberately
returns `insufficient-evidence`.

## Inputs

The JSON root has `schema_version: 1`, `baseline`, `alternative`, `equivalence`,
`required_checks`, `objectives` and `regression_budgets`. Paths under
`model_artifact` resolve relative to the input manifest. The CLI verifies their
SHA-256 bytes before creating an output directory. Python `compare(data)` is a
pure manifest evaluator and does not inspect files.

Each model has:

| Field | Meaning |
| --- | --- |
| `id` | Distinct stable model identifier |
| `stage` | `conceptual` or `specified`; not a qualification status |
| `model_artifact` | `path` and lowercase 64-character `sha256` |
| `inventory_complete`, `interfaces_complete` | Explicit booleans; false blocks recommendation to develop |
| `accounting_evidence` | References to complete BOM and interface accounting |
| `inventory` | Entries with unique `id`, `description`, positive integer `quantity`, `category`, `evidence` |
| `metrics` | Measurements below; use JSON `null` for unknowns |
| `checks` | Named check objects, with `status` and `evidence` |

Count every installed physical item consistently in both inventories, including
individual fasteners, connectors and cable segments. `installed_parts` must equal
the sum of inventory quantities. An inventory entry is not a substitute for a
reviewed complete BOM; `inventory_complete` is an explicit supplied claim.

The alternative also has `layer`, with `kind`, `description`, `status`
(`conceptual` or `specified`) and `evidence`. These fields must refer to the
actual implemented layer before marking it specified. Internal wiring, mounting
hardware and required service space cannot disappear into a proxy box.

`layer.inventory_ids` identifies the actual rows implementing that layer, including
its individual fittings. `interfaces_changed` is an explicit boolean, or `null`
while unknown. When true, `connection_changes` lists unique connection IDs,
distinct `from_endpoint`/`to_endpoint`, implementing `inventory_ids`,
`wire_length_mm`, `terminations` and `evidence`. Hardware IDs must resolve in both
the layer list and candidate inventory. Layer wire/termination subtotals cannot
exceed complete candidate measurements. When false, provide
`connections_unchanged_reason`, `connections_unchanged_evidence` and an empty
change list. This is a reviewed declaration, not an inferred absence of wiring.
Missing accounting remains insufficient evidence. Keep the full endpoint/net map
in the referenced evidence; this calculator checks references and subtotals,
not electrical connectivity or the content of external files.

## Measurements and budgets

All engineering measurements are minimized in this version:

| Metric | Scope |
| --- | --- |
| `wire_length_mm` | Complete installed routed length, including service loops |
| `terminations` | Every wire termination, including new intermediate contacts |
| `installed_parts` | Complete inventory quantities |
| `mass_g` | Installed assembly, including wiring and hardware |
| `cost_usd` | Comparable quantity/date/currency procurement basis |
| `envelope_volume_mm3` | Consistently measured installation envelope |
| `assembly_steps` | Same defined installation procedure/granularity |
| `service_disconnects` | Connections undone for the same service operation |

Each model must account for all eight metrics. Unknown or absent values block a
positive recommendation. Measurements are finite, nonnegative; counts are
integers. Optional `display_triangles` and `display_bodies` are reported separately
and cannot be objectives. Bounding-box volume does not prove fit; actual
clearance, bend radii and access remain checks.

`objectives` maps one or more engineering metrics to an object containing a
positive `minimum_improvement` in that metric's units. At least one objective
must meet its threshold. `regression_budgets` gives each of the eight metrics
an explicit allowed absolute increase; zero means no regression. This exposes
tradeoffs instead of hiding them behind a weighted score. Decision thresholds
use decimal arithmetic; an increase exactly equal to its budget is allowed.
Reports encode deltas as JSON numbers. Record measurement
methods, uncertainties and supplier assumptions in the referenced evidence;
use conservative values when uncertainty could reverse a conclusion.

## Equivalence and physical gates

`equivalence.functional` and `equivalence.electrical` each contain `status`
(`pass`, `fail`, `unknown`) and `evidence` (a list of references). Functional
equivalence covers the same operating/service requirements. Electrical
equivalence needs reviewed endpoint/net mappings, ratings, protection and
protocol constraints; terminals are not universal replacements for USB/coax.

`required_checks` contains at least `geometry_validity`, `clearance`,
`electrical_ratings` and `assembly_access`, with matching checks in both models.
Add `bend_radius`, `continuous_motion`, `fastener_engagement` or other gates
when relevant. Every supplied check is evaluated, including ones outside the
required list, so a reported failure cannot disappear. A pass without evidence
is unknown. Duplicate JSON keys are rejected. Store tool versions, source
hashes, scope and tolerances with the actual geometry results; a static overlap
check does not establish continuous motion or bolt-removal clearance.

## Decision and output

- Known failed gates or exceeded regression budgets: `keep-baseline`.
- Otherwise, missing/unknown evidence, conceptual hardware, incomplete accounting
  or unspecified budgets: `insufficient-evidence`.
- Otherwise, at least one objective meets its threshold: `develop-alternative`.
- Otherwise: `keep-baseline` (no demonstrated benefit).

Keeping a baseline preserves design control; it does not qualify that baseline.
Developing an alternative is a next-step recommendation, not final acceptance.
The output's `verification_scope` is always `supplied-manifest-only` and
`promotion_authorized` is false. Evidence references are not opened or validated
by this calculator. The caller reviews their authenticity and scope.

The output directory must not exist. It receives the exact input manifest
(`comparison.json`), deterministic JSON/Markdown reports and `replay.json` with
absolute model paths for a local rerun. Repeated evaluation of unchanged inputs
produces identical reports. Source models remain unchanged in their original
locations; large CAD files are not copied into the report. Keep those files
available or archive them through the owning research workflow. The original
manifest copy preserves its relative references as evidence; use `replay.json`
to rerun from the output folder. Replay manifests are local references, not
self-contained model archives.
