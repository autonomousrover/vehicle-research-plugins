---
name: check-geometry
description: Use when auditing CAD mesh topology, B-rep solid validity, sketch endpoint gaps or overlapping sketch lines, or evaluating a bounded FreeCAD repair on a copy.
---

# Check CAD geometry

Use the [request contract](../../references/geometry-requests.md) to run the
[geometry CLI](../../scripts/geometry.py). Start with `doctor` for the chosen
Python interpreter. A missing FreeCAD route leaves the native check pending.
The specialist template is available through the explicit `install-agent`
command for the requested project.

1. Identify the authoritative input and the defect or operation the user needs
   to evaluate. Confirm units and select the final objects by FreeCAD internal
   name for FCStd files. A document may contain both a final body and earlier
   features representing the same material.
2. Route by representation. Use the **mesh** audit for open or disconnected
   surfaces, non-manifold edges, orientation and self-intersections. Use the
   **B-rep** audit for shape validity, closed solids, volumes and optional
   detailed OpenCASCADE BOP checks. Use the **sketch** audit for supported
   endpoint gaps, duplicate or overlapping straight lines, wire closure and
   constraint state. Treat unjoined ends as
   candidates to check against profile intent. Mesh closure describes triangles.
   Solid validity requires B-rep evidence.
3. Run one audit request in a fresh output directory. Use the consuming project's
   `research-workflow:job-dispatch` process for expensive work. Record the source
   hash, selected objects, units, tool versions, tolerance and result. Use the
   [native tool reference](../../references/freecad-tools.md) when the adapter's
   scope leaves a manual check pending.
4. Repair only when authorized and choose one named operation. For a sketch,
   select one reported endpoint pair and specify a motion limit. Review the
   before and after measurements and verify that the source hash is unchanged.
   Compare the artifact with the relevant dimensions and intent before any
   adoption. Keep whole-assembly fit, continuous clearance and manufacturing
   acceptance pending until supported by their own evidence.

Use optional retopology when the task calls for a new surface mesh. Record
settings and verify repeatability per the tool reference. A retopologized mesh
contains new polygons. A parametric B-rep still requires reconstruction and
validation. Cable routing also requires its own endpoints, bend radii,
clearance and service constraints.
