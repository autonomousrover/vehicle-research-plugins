#!/usr/bin/env python3
"""FreeCAD subprocess adapter for geometry.py. Requires native FreeCAD modules."""

from importlib import import_module
import json
from math import dist, isfinite
from os import link
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from geometry import MESH_REPAIRS, RESPONSE_PREFIX, sha256, sketch_gaps, sketch_line_conflicts, validate_request


REQUIRED_MODULES = {"mesh": ("Mesh",), "brep": ("Part",), "sketch": ("Part", "Sketcher")}


def load_modules(names):
    modules = {}
    missing = {}
    for name in ("FreeCAD", *names):
        try:
            modules[name] = import_module(name)
        except (ImportError, OSError) as error:
            missing[name] = str(error)
            if name == "FreeCAD":
                break
    return modules, missing


def versions(modules):
    return {
        "native_python": sys.version.split()[0],
        "freecad_version": list(modules["FreeCAD"].Version()) if "FreeCAD" in modules else None,
        "occt_version": getattr(modules.get("Part"), "OCC_VERSION", None),
    }


def probe():
    modules, missing = load_modules(("Part", "Mesh", "Sketcher"))
    return {
        "available": "FreeCAD" in modules,
        "routes": {
            kind: all(name in modules for name in ("FreeCAD", *names))
            for kind, names in REQUIRED_MODULES.items()
        },
        "missing_modules": missing,
        "tools": versions(modules),
    }


def mesh_measurements(mesh):
    if mesh.CountFacets == 0:
        raise ValueError("native mesh has no facets")
    return {
        "point_count": mesh.CountPoints,
        "facet_count": mesh.CountFacets,
        "component_count": mesh.countComponents(),
        "mesh_is_solid": mesh.isSolid(),
        "non_manifold_edges": mesh.hasNonManifolds(),
        "self_intersections": mesh.hasSelfIntersections(),
        "inconsistent_orientation": mesh.hasNonUniformOrientedFacets(),
    }


def brep_measurements(shape, bop_check):
    if shape.isNull():
        raise ValueError("native B-rep is null")
    details = None
    try:
        shape.check(bop_check)
    except ValueError as error:
        details = str(error)
    solids = shape.Solids
    return {
        "shape_type": shape.ShapeType,
        "face_count": len(shape.Faces),
        "solid_count": len(solids),
        "closed": shape.isClosed(),
        "solids_closed": bool(solids) and all(solid.isClosed() for solid in solids),
        "valid": shape.isValid(),
        "volume_mm3": sum(solid.Volume for solid in solids) if solids else None,
        "max_subshape_tolerance_mm": shape.globalTolerance(1),
        "geometry_check": {"valid": details is None, "bop": bop_check, "detail": details},
    }


def sketch_endpoints(sketch, part):
    endpoints = {}
    lines = {}
    unsupported = []
    construction_count = 0
    for index, geometry in enumerate(sketch.Geometry):
        if sketch.getConstruction(index):
            construction_count += 1
        elif isinstance(geometry, (part.LineSegment, part.ArcOfCircle)):
            for position in (1, 2):
                point = sketch.getPoint(index, position)
                coordinate = (point.x, point.y, point.z)
                if not all(map(isfinite, coordinate)):
                    raise ValueError(f"non-finite sketch endpoint {index}:{position}")
                endpoints[index, position] = coordinate
            if isinstance(geometry, part.LineSegment):
                lines[index] = (endpoints[index, 1], endpoints[index, 2])
        elif not isinstance(geometry, part.Circle):
            unsupported.append({"index": index, "type": type(geometry).__name__})
    return endpoints, lines, unsupported, construction_count


def sketch_measurements(sketch, request, part):
    endpoints, lines, unsupported, construction_count = sketch_endpoints(sketch, part)
    shape = sketch.Shape
    wires = [] if shape.isNull() else shape.Wires
    return {
        "geometry_count": len(sketch.Geometry),
        "constraint_count": len(sketch.Constraints),
        "fully_constrained": sketch.FullyConstrained,
        "object_valid": sketch.isValid(),
        "object_status": sketch.getStatusString(),
        "wire_count": len(wires),
        "open_wire_count": sum(not wire.isClosed() for wire in wires),
        "construction_geometry_count": construction_count,
        "external_reference_count": len(sketch.ExternalGeometry),
        "unsupported_geometry": unsupported,
        **sketch_gaps(endpoints, request["sketch_coincidence_mm"], request["sketch_search_mm"]),
        **sketch_line_conflicts(lines, request["sketch_coincidence_mm"]),
    }


def selected_geometry(doc, request, kind):
    for name in request["objects"]:
        obj = doc.getObject(name)
        if obj is None:
            raise ValueError(f"no object named {name!r} in the native document")
        if kind == "sketch":
            if not obj.isDerivedFrom("Sketcher::SketchObject"):
                raise ValueError(f"object {name!r} is not a Sketcher sketch")
            yield name, obj
        else:
            prop = "Mesh" if kind == "mesh" else "Shape"
            instance = getattr(obj, prop, None)
            if instance is None:
                raise ValueError(f"object {name!r} has no {prop} property")
            yield name, instance


def repair_sketch(sketch, request, before, modules, evidence):
    part = modules["Part"]
    if sketch.ExternalGeometry or not all(isinstance(geo, part.LineSegment) for geo in sketch.Geometry):
        raise ValueError("sketch-coincide supports straight-line sketches without external references")
    if before["construction_geometry_count"]:
        raise ValueError("sketch-coincide requires a sketch without construction geometry")
    repair = request["repair"]
    first, second = sorted(tuple(end) for end in repair["endpoints"])
    if [list(first), list(second)] not in [gap["endpoints"] for gap in before["nearby_pairs"]]:
        raise ValueError("repair.endpoints must identify one reported nearby unjoined pair")
    points_before, *_ = sketch_endpoints(sketch, part)
    sketch.addConstraint(modules["Sketcher"].Constraint("Coincident", *first, *second))
    evidence["solver_status"] = sketch.solve()
    if evidence["solver_status"] != 0:
        raise ValueError(f"native sketch solver status {evidence['solver_status']}")
    if not sketch.recompute() or not sketch.isValid():
        raise ValueError(f"native sketch recompute failed: {sketch.getStatusString()}")
    points_after, *_ = sketch_endpoints(sketch, part)
    if points_after.keys() != points_before.keys():
        raise ValueError("sketch endpoint inventory changed during recompute")
    evidence["pair_distance_mm"] = dist(points_after[first], points_after[second])
    evidence["max_observed_motion_mm"] = max(dist(point, points_after[end]) for end, point in points_before.items())
    if evidence["max_observed_motion_mm"] > repair["max_move_mm"]:
        raise ValueError("sketch repair exceeds max_move_mm")
    if evidence["pair_distance_mm"] > request["sketch_coincidence_mm"]:
        raise ValueError("native solver did not close the selected pair to sketch_coincidence_mm")


def measure(geometry, request, modules):
    kind = request["kind"]
    if kind == "mesh":
        return mesh_measurements(geometry)
    if kind == "brep":
        return brep_measurements(geometry, request["bop_check"])
    return sketch_measurements(geometry, request, modules["Part"])


def repair_to_copy(geometry, doc, name, request, modules, output, result):
    repair = request["repair"]
    operation = repair["operation"]
    evidence = {"object": name, "operation": operation, "outcome": "withheld", "artifact": None}
    result["repair"] = evidence
    kind = request["kind"]
    filename = {"mesh": "repaired.stl", "brep": "repaired.brep", "sketch": "repaired.FCStd"}[kind]
    with TemporaryDirectory(prefix=".candidate-", dir=output) as scratch:
        path = Path(scratch) / filename
        if kind == "mesh":
            candidate = geometry.copy()
            getattr(candidate, MESH_REPAIRS[operation])()
            candidate.write(str(path))
            candidate = modules["Mesh"].Mesh(str(path))
        elif kind == "brep":
            candidate = geometry.copy()
            # The three-argument binding returns post-fix isValid(), even for a valid no-op.
            evidence["native_fix_valid"] = candidate.fix(
                repair["precision_mm"], repair["min_tolerance_mm"], repair["max_tolerance_mm"],
            )
            if not evidence["native_fix_valid"]:
                raise ValueError("native fix returned an invalid B-rep")
            candidate.exportBrep(str(path))
            candidate = modules["Part"].read(str(path))
        else:
            repair_sketch(geometry, request, result["before"][name], modules, evidence)
            candidate = geometry
            doc.saveCopy(str(path))
        measurements = measure(candidate, request, modules)
        result["after"] = {name: measurements}
        if kind == "brep":
            if not measurements["valid"] or not measurements["geometry_check"]["valid"]:
                raise ValueError("exported B-rep failed the requested geometry checks")
            if measurements["max_subshape_tolerance_mm"] > repair["max_tolerance_mm"]:
                raise ValueError("repaired B-rep exceeds max_tolerance_mm")
        if not path.is_file() or not path.stat().st_size:
            raise RuntimeError("native operation did not write a candidate file")
        artifact_hash = sha256(path)
        link(path, output / filename)
        evidence["artifact"] = {"path": filename, "sha256": artifact_hash}
        evidence["outcome"] = "candidate_written"


def document_results(result, request):
    kind = request["kind"]
    pending = result["unresolved_checks"]
    if kind == "brep" and not request["bop_check"]:
        pending.append("Detailed OpenCASCADE BOP check was not requested.")
    if kind == "mesh":
        pending.append("Check duplicate facets and geometric degeneracy in FreeCAD Mesh Evaluation as needed.")
    if kind == "sketch":
        pending.append("Sketch profile intent, intersections and unsupported curves require review.")
    if result["repair"] and result["repair"]["artifact"]:
        pending.append("Review candidate geometry and design intent before adoption.")
    observed = result["after"] if result["status"] == "completed" and result["after"] else result["before"]
    for name, geometry in (observed or {}).items():
        if kind == "mesh" and (
            not geometry["mesh_is_solid"] or geometry["non_manifold_edges"]
            or geometry["self_intersections"] or geometry["inconsistent_orientation"]
        ):
            pending.append(f"{name}: resolve flagged native mesh topology checks for the intended use.")
        if kind == "brep" and (
            not geometry["valid"] or not geometry["geometry_check"]["valid"] or not geometry["solids_closed"]
        ):
            pending.append(f"{name}: selected B-rep did not establish valid closed solids.")
        if kind == "sketch" and (
            geometry["duplicate_line_pairs"] or geometry["collinear_line_overlaps"] or geometry["short_line_indices"]
        ):
            pending.append(f"{name}: review flagged duplicate, overlapping or short sketch lines.")


def audit(request, output):
    kind = request["kind"]
    modules, missing = load_modules(REQUIRED_MODULES[kind])
    result = {
        "status": "unavailable" if missing else "failed",
        "tools": versions(modules),
        "before": None,
        "after": None,
        "repair": None,
        "failures": [f"{name}: {error}" for name, error in missing.items()],
        "unresolved_checks": [],
    }
    if missing:
        return result
    freecad = modules["FreeCAD"]
    doc = None
    stage = "open source"
    try:
        if Path(request["source"]).suffix.lower() == ".fcstd":
            doc = freecad.openDocument(request["source"])
            selections = selected_geometry(doc, request, kind)
        else:
            loader = modules["Mesh"].Mesh if kind == "mesh" else modules["Part"].read
            selections = [("$file", loader(request["source"]))]
        result["before"] = {}
        for name, geometry in selections:
            stage = f"audit {name}"
            result["before"][name] = measure(geometry, request, modules)
            if "repair" in request:
                stage = f"repair {name}"
                repair_to_copy(geometry, doc, name, request, modules, output, result)
            stage = "select next object"
        result["status"] = "completed"
    except Exception as error:
        result["failures"].append(f"{stage}: {type(error).__name__}: {error}")
    finally:
        if doc is not None:
            freecad.closeDocument(doc.Name)
    document_results(result, request)
    return result


if __name__ == "__main__":
    if sys.argv[1:] == ["probe"]:
        response = probe()
    elif len(sys.argv) == 3 and sys.argv[1] == "audit":
        response = audit(validate_request(json.load(sys.stdin), Path.cwd()), Path(sys.argv[2]))
    else:
        sys.exit("Use geometry.py to invoke the FreeCAD adapter.")
    print("\n" + RESPONSE_PREFIX + json.dumps(response, allow_nan=False), flush=True)
