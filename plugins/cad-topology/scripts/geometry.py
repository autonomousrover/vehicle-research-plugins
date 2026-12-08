#!/usr/bin/env python3
"""Validate and orchestrate scoped geometry checks with an optional FreeCAD runtime."""

import argparse
from hashlib import file_digest
from itertools import combinations
import json
from math import dist, hypot, isfinite
from pathlib import Path
import re
from shutil import which
import subprocess
import sys
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile
from zlib import error as ZipCompressionError


ROOT = Path(__file__).resolve().parents[1]
ADAPTER = ROOT / "scripts/native_freecad.py"
RESPONSE_PREFIX = "CAD_TOPOLOGY_RESULT="
SUFFIXES = {
    "mesh": {".stl", ".obj", ".fcstd"},
    "brep": {".brep", ".brp", ".step", ".stp", ".fcstd"},
    "sketch": {".fcstd"},
}
MESH_REPAIRS = {
    "mesh-remove-duplicate-facets": "removeDuplicatedFacets",
    "mesh-harmonize-normals": "harmonizeNormals",
}


def require_fields(data, required, optional, context):
    if not isinstance(data, dict):
        raise ValueError(f"{context} must be an object")
    missing = required - data.keys()
    extra = data.keys() - required - optional
    if missing or extra:
        raise ValueError(f"{context}: missing {sorted(missing)}, unexpected {sorted(extra)}")


def positive_number(value, field):
    if type(value) in (int, float) and value > 0:
        try:
            if isfinite(value):
                return float(value)
        except OverflowError:
            pass
    raise ValueError(f"{field} must be a finite positive number")


def validate_repair(repair, kind, source_format, objects):
    require_fields(
        repair, {"operation"},
        {"precision_mm", "min_tolerance_mm", "max_tolerance_mm", "endpoints", "max_move_mm"},
        "repair",
    )
    if source_format == ".fcstd" and len(objects) != 1:
        raise ValueError("repair requires exactly one selected object")
    operation = repair["operation"]
    if kind == "mesh" and isinstance(operation, str) and operation in MESH_REPAIRS:
        require_fields(repair, {"operation"}, set(), "repair")
    elif kind == "brep" and operation == "brep-fix":
        fields = ["min_tolerance_mm", "precision_mm", "max_tolerance_mm"]
        require_fields(repair, {"operation", *fields}, set(), "repair")
        minimum, precision, maximum = [positive_number(repair[key], f"repair.{key}") for key in fields]
        if not minimum <= precision <= maximum:
            raise ValueError("repair requires min_tolerance_mm <= precision_mm <= max_tolerance_mm")
    elif kind == "sketch" and operation == "sketch-coincide":
        require_fields(repair, {"operation", "endpoints", "max_move_mm"}, set(), "repair")
        positive_number(repair["max_move_mm"], "repair.max_move_mm")
        ends = repair["endpoints"]
        if (
            not isinstance(ends, list) or len(ends) != 2
            or not all(
                isinstance(end, list) and len(end) == 2
                and type(end[0]) is int and end[0] >= 0
                and type(end[1]) is int and end[1] in (1, 2)
                for end in ends
            )
            or ends[0][0] == ends[1][0]
        ):
            raise ValueError("repair.endpoints must specify start (1) or end (2) on two distinct geometries")
    else:
        raise ValueError(f"repair.operation {operation!r} is unsupported for {kind}")


def validate_request(data, base):
    require_fields(
        data, {"schema_version", "source", "kind", "units"},
        {"objects", "bop_check", "sketch_coincidence_mm", "sketch_search_mm", "repair"},
        "request",
    )
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ValueError("schema_version must be 1")
    kind = data["kind"]
    if not isinstance(kind, str) or kind not in SUFFIXES:
        raise ValueError("kind must be mesh, brep or sketch")
    if data["units"] != "mm":
        raise ValueError("units must be mm (convert unitless mesh coordinates before requesting an audit)")
    if not isinstance(data["source"], str) or not data["source"].strip():
        raise ValueError("source must be a file path relative to the request or an absolute file path")
    source = (base / data["source"]).resolve(strict=True)
    source_format = source.suffix.lower()
    if not source.is_file() or source_format not in SUFFIXES[kind]:
        raise ValueError(f"source must be a {kind} file with one of {sorted(SUFFIXES[kind])}")
    objects = data.get("objects")
    if source_format == ".fcstd":
        if (
            not isinstance(objects, list) or not objects
            or any(not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) for name in objects)
            or len(objects) != len(set(objects))
        ):
            raise ValueError("objects must list unique FreeCAD internal object names for an FCStd source")
    elif "objects" in data:
        raise ValueError("objects is only accepted with an FCStd source")
    if "bop_check" in data and (kind != "brep" or type(data["bop_check"]) is not bool):
        raise ValueError("bop_check must be a boolean and is available only for brep")
    sketch_fields = {"sketch_search_mm", "sketch_coincidence_mm"}
    if kind == "sketch":
        if not sketch_fields <= data.keys():
            raise ValueError("sketch_search_mm and sketch_coincidence_mm are required for sketch")
        coincidence = positive_number(data["sketch_coincidence_mm"], "sketch_coincidence_mm")
        search = positive_number(data["sketch_search_mm"], "sketch_search_mm")
        if search <= coincidence:
            raise ValueError("sketch_search_mm must exceed sketch_coincidence_mm")
    elif sketch_fields & data.keys():
        raise ValueError("sketch tolerances are only accepted for sketch")
    if "repair" in data:
        validate_repair(data["repair"], kind, source_format, objects)
    normalized = {**data, "source": str(source)}
    if kind == "brep":
        normalized.setdefault("bop_check", False)
    return normalized


def sketch_gaps(endpoints, coincidence_mm, search_mm):
    unjoined = set(endpoints)
    ids = sorted(endpoints)
    for first, second in combinations(ids, 2):
        if first[0] != second[0] and dist(endpoints[first], endpoints[second]) <= coincidence_mm:
            unjoined.discard(first)
            unjoined.discard(second)
    unjoined = sorted(unjoined)
    nearby = []
    for first, second in combinations(unjoined, 2):
        if first[0] != second[0]:
            distance = dist(endpoints[first], endpoints[second])
            if distance <= search_mm:
                nearby.append({"endpoints": [list(first), list(second)], "distance_mm": distance})
    return {"unjoined_endpoints": [list(end) for end in unjoined], "nearby_pairs": nearby}


def project_onto_line(line, length, points):
    start, end = line
    direction = tuple((b - a) / length for a, b in zip(start, end))
    projections = []
    for point in points:
        offset = tuple(b - a for a, b in zip(start, point))
        position = sum(distance * axis for distance, axis in zip(offset, direction))
        deviation = hypot(*(distance - position * axis for distance, axis in zip(offset, direction)))
        projections.append((position, deviation))
    return projections


def sketch_line_conflicts(lines, tolerance_mm):
    """Classify line pairs using sketch-local endpoints in millimetres."""
    lengths = {index: dist(*lines[index]) for index in sorted(lines)}
    short_lines = [index for index, length in lengths.items() if length <= tolerance_mm]
    duplicates = []
    overlaps = []
    candidates = (index for index, length in lengths.items() if length > tolerance_mm)
    for first, second in combinations(candidates, 2):
        line_a, line_b = lines[first], lines[second]
        if any(
            all(dist(a, b) <= tolerance_mm for a, b in zip(line_a, ordered_b))
            for ordered_b in (line_b, line_b[::-1])
        ):
            duplicates.append([first, second])
            continue
        projected_b = project_onto_line(line_a, lengths[first], line_b)
        projected_a = project_onto_line(line_b, lengths[second], line_a)
        if any(deviation > tolerance_mm for _, deviation in projected_b + projected_a):
            continue
        low, high = sorted(position for position, _ in projected_b)
        overlap = min(lengths[first], high) - max(0.0, low)
        if overlap > tolerance_mm:
            overlaps.append({"geometry_indices": [first, second], "overlap_mm": overlap})
    return {
        "duplicate_line_pairs": duplicates,
        "collinear_line_overlaps": overlaps,
        "short_line_indices": short_lines,
    }


def sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def require_self_contained_sketch_source(source):
    """Inspect FreeCAD's saved dependency metadata without resolving any links."""
    try:
        with ZipFile(source) as archive:
            if archive.namelist().count("Document.xml") != 1:
                raise ValueError("expected one Document.xml in the FCStd archive")
            with archive.open("Document.xml") as manifest:
                document = ElementTree.parse(manifest).getroot()
    except (BadZipFile, ElementTree.ParseError, OSError, RuntimeError, ZipCompressionError) as error:
        raise ValueError(f"could not inspect FCStd Document.xml: {error}") from error
    if document.tag != "Document":
        raise ValueError("expected a FreeCAD Document root in Document.xml")
    for element in document.iter():
        if element.tag in ("XLink", "PropertyXLink") and element.get("file"):
            raise ValueError(f"external document dependency {element.get('file')!r}")
        if element.tag == "Property" and element.get("type") == "App::PropertyFile":
            for value in element.iter("String"):
                if value.get("value"):
                    raise ValueError(f"external file dependency {value.get('value')!r}")


def call_adapter(python, command, *args, request=None):
    child = subprocess.run(
        [python, str(ADAPTER), command, *map(str, args)],
        input=json.dumps(request, allow_nan=False),
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    for line in reversed(child.stdout.splitlines()):
        if line.startswith(RESPONSE_PREFIX) and child.returncode == 0:
            return json.loads(line.removeprefix(RESPONSE_PREFIX))
    detail = child.stderr.strip() or child.stdout.strip() or "no geometry response"
    raise RuntimeError(f"FreeCAD adapter exited with {child.returncode}: {detail}")


def doctor(python):
    try:
        freecad = call_adapter(python, "probe")
    except (OSError, RuntimeError, ValueError) as error:
        freecad = {"available": False, "detail": str(error)}
    instant_meshes = which("instant-meshes") or which("Instant Meshes") or which("InstantMeshes")
    return {
        "python": sys.version.split()[0],
        "freecad_python": python,
        "freecad": freecad,
        "instant_meshes": {"on_path": instant_meshes},
    }


def read_unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def audit(request_file, output, python):
    data = json.loads(request_file.read_text(encoding="utf-8"), object_pairs_hook=read_unique_object)
    request = validate_request(data, request_file.resolve().parent)
    source = Path(request["source"])
    source_hash = sha256(source)
    output = output.absolute()
    try:
        output.mkdir()
    except OSError as error:
        raise ValueError(f"cannot reserve output directory {output}: {error}") from error
    result = {
        "schema_version": 1,
        "status": "failed",
        "source": {"path": str(source), "sha256": source_hash, "unchanged": None},
        "parameters": {key: value for key, value in request.items() if key != "source"},
        "tools": {"orchestrator_python": sys.version.split()[0], "freecad_python": python},
        "before": None,
        "after": None,
        "repair": None,
        "failures": [],
        "unresolved_checks": [],
    }
    try:
        if request.get("repair", {}).get("operation") == "sketch-coincide":
            result["repair"] = {
                "object": request["objects"][0], "operation": "sketch-coincide",
                "outcome": "withheld", "artifact": None,
            }
            try:
                require_self_contained_sketch_source(source)
            except ValueError as error:
                raise ValueError(f"sketch repair requires a self-contained FCStd source: {error}") from error
        native = call_adapter(python, "audit", output, request=request)
        result["tools"].update(native.pop("tools"))
        result.update(native)
    except (OSError, RuntimeError, ValueError) as error:
        if isinstance(error, OSError):
            result["status"] = "unavailable"
        result["failures"].append(str(error))
    try:
        result["source"]["unchanged"] = sha256(source) == source_hash
    except OSError as error:
        result["failures"].append(f"cannot recheck source hash: {error}")
    if result["source"]["unchanged"] is not True:
        result["status"] = "failed"
        result["failures"].append("source bytes could not be verified against the recorded SHA-256")
    if result["status"] != "completed":
        result["unresolved_checks"].append("Requested native audit or repair did not complete.")
    result["unresolved_checks"].append("Assembly fit, continuous clearance and manufacturing acceptance require separate evidence.")
    path = output / "result.json"
    with path.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    return path, result["status"]


def install_agent(root):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("--root must be an existing project directory")
    codex = root / ".codex"
    agents = codex / "agents"
    if codex.is_symlink() or agents.is_symlink():
        raise ValueError("agent install conflict: project agent directory may not be a symlink")
    agents.mkdir(parents=True, exist_ok=True)
    source = ROOT / "agents/cad_geometry_specialist.toml"
    target = agents / source.name
    content = source.read_bytes()
    try:
        with target.open("xb") as stream:
            stream.write(content)
    except FileExistsError:
        if target.is_symlink() or not target.is_file() or target.read_bytes() != content:
            raise ValueError(f"agent install conflict: {target}") from None
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    probe = commands.add_parser("doctor", help="Report optional tool availability")
    run = commands.add_parser("audit", help="Run a native FreeCAD audit request")
    for command in (probe, run):
        command.add_argument("--freecad-python", default=sys.executable, help="Python interpreter able to import FreeCAD")
    run.add_argument("request", type=Path)
    run.add_argument("--output", required=True, type=Path, help="New directory whose parent already exists")
    install = commands.add_parser("install-agent", help="Install the distributed agent in one project")
    install.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "doctor":
            print(json.dumps(doctor(args.freecad_python), indent=2, sort_keys=True))
        elif args.command == "install-agent":
            print(install_agent(args.root))
        else:
            path, status = audit(args.request, args.output, args.freecad_python)
            print(path)
            return 0 if status == "completed" else 1
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(2, f"{error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
