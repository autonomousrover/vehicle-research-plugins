# CAD topology and assembly simplification

Approved scope: two independently installable plugins in
`autonomousrover/vehicle-research-plugins`. The user approved this design on
2026-12-08. This is tooling work, not a change to an active vehicle design.

## cad-topology

One `check-geometry` skill and `cad_geometry_specialist` agent. Classify mesh,
sketch and B-rep inputs before selecting operations. Use native FreeCAD checks
and explicit, bounded repair operations on copies. Record input hashes, units,
tool versions, parameters, operation results and unresolved checks. Never infer
solid validity from display triangles or manufacturing acceptance from a repair.
Document optional open-source retopology separately from basic mesh repair;
record deterministic settings and verify repeatability. Cable routing remains
a distinct constrained modeling task.

Provide a standard-library orchestration CLI and a FreeCAD Python adapter for
native mesh/solid/sketch audits and narrowly selected repair operations. Native
dependencies are optional at install time; missing capabilities are reported,
not replaced by synthetic geometry results. Preserve source bytes and use new
output directories. Whole-assembly fits and continuous clearance require their
own evidence. Native tests use generated tiny fixtures on a hosted runner.

## cad-simplification

One `compare-assemblies` skill and `assembly_simplification_specialist` agent.
Compare a baseline with one bounded alternative using an intermediate connection
or mounting layer. Miniature DIN rail is a candidate part, alongside connector
panels, junction boards, trays and direct mounting. It is never mandatory.

An abstract layer initially has an interface map and an assumed envelope. It
remains conceptual until its hardware, connections and physical constraints are
accounted for. Include all added terminals, connectors, brackets, fasteners,
wire segments, bends and service access in the comparison. Use native geometry
evidence from cad-topology when available, or retain unknown checks explicitly.

A deterministic comparison CLI validates a JSON comparison, reports objective
deltas and returns `keep-baseline`, `develop-alternative`, or
`insufficient-evidence`. Functional/netlist equivalence and user-selected
physical gates precede any recommendation. Display faces/body counts are only
representation metrics. A candidate must improve an explicit engineering
objective and respect explicit regression budgets. A recommendation to develop
is not permission to promote a candidate or a manufacturing qualification.

## Packaging and boundaries

Each plugin starts at 0.1.0 and ships a manifest, skill, agent TOML, usage
references, executable helpers and a tiny example. Register both in the
marketplace and its next release manifest. Agent templates require explicit
project installation and refuse conflicting definitions. Installation does not
run CAD, start jobs, install native tools, schedule work, publish research or
change MCP data. Python CLIs require 3.11+ and the standard library only;
FreeCAD is a separate native runtime for the adapter.

Heavy CAD, mesh operations, downloads and full builds use research-workflow's
shared-host job dispatcher. Denied local capacity is preserved. Use the existing
GitHub-hosted validation and a resource-admitted native smoke job. Keep the
existing research plugins and records unchanged except marketplace integration.

## Acceptance

Meaningful unit tests cover input validation, unknown/failing gates, meaningful
engineering tradeoffs, source/output preservation and agent conflicts. Native
tests exercise actual FreeCAD on generated mesh, sketch and solid fixtures.
Package tests verify reproducible independent ZIPs and reachable references.
Run the full repository suite and marketplace checker on the hosted runner.
Exercise both skills with independent realistic requests, then review the diff.
Report implemented, hosted-tested, released and installed states separately.
