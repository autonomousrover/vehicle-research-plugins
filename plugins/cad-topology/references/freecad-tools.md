# Native geometry tools

## FreeCAD

- **Meshes.** The adapter uses native triangle mesh connectivity, solidity,
  edge-manifold, self-intersection and orientation checks. FreeCAD's Mesh
  Evaluation panel exposes additional manual diagnostics and repairs, including
  holes, duplicate facets and degeneracies. The headless audit leaves duplicate
  facets and geometric degeneracy pending. The native Python cleanup methods
  modify meshes. Record the specific action and re-audit a fresh copy.
  [Mesh Evaluation](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Mesh_Evaluation.md) · [Mesh Python API source](https://github.com/FreeCAD/FreeCAD/blob/1.0.2/src/Mod/Mesh/App/MeshPy.xml)
- **B-rep.** Use Part Check Geometry on selected shapes when you need to inspect
  offending subshapes or run additional visual diagnostics. Pair overall kernel
  validity with topology type and closed-solid evidence. Save before and after
  checks if trying OpenCASCADE shape fixing. The three-argument fixer returns
  the resulting B-rep's validity.
  [Part Check Geometry](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Part_CheckGeometry.md) · [TopoShape Python implementation](https://github.com/FreeCAD/FreeCAD/blob/1.0.2/src/Mod/Part/App/TopoShapePyImp.cpp)
- **Sketches.** Use Sketcher Validate Sketch and inspect the solver when a
  profile needs scrutiny beyond line and circular-arc endpoint gaps and
  straight-line duplicates and overlaps. Review whether each open end is
  intentional before applying any coincidence action.
  [Validate Sketch](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Sketcher_ValidateSketch.md) · [Sketch Python implementation](https://github.com/FreeCAD/FreeCAD/blob/1.0.2/src/Mod/Sketcher/App/SketchObjectPyImp.cpp)

## Optional remeshing with Instant Meshes

Instant Meshes is an open-source, field-aligned retopology tool. It produces a new
surface mesh with new vertex locations and connectivity. Use it when the task
needs a different polygon layout and set geometric error limits before comparing
results. Retopology offers no guarantee of reconstructing a B-rep or its design
history. [Instant Meshes](https://github.com/wjakob/instant-meshes)

Inspect the installed executable's `--help` before using batch mode. For builds
that expose them, request `--deterministic --threads 1`. Record the executable
version or revision and hash, target face or vertex count, symmetry, crease
angle, input hash and complete command. Repeat with the same parameters in a
separate output directory. Compare hashes and geometry, investigate differences,
and check deviation, closure and feature preservation before adoption.
[Upstream batch option parsing](https://github.com/wjakob/instant-meshes/blob/master/src/main.cpp)

Run expensive native checks, remeshing and exports using the consuming project's
`research-workflow:job-dispatch` guidance and shared host state. Keep the observed
run ID and terminal checkpoint with the request and result.
