"""Hosted smoke fixtures. Run with a Python that imports real FreeCAD modules."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import FreeCAD
import Mesh
import Part
import Sketcher  # Ensures the full native runtime is available for the fixtures.


CLI = Path(__file__).resolve().parents[1] / "plugins/cad-topology/scripts/geometry.py"


class NativeTopologySmoke(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.request_number = 0

    def audit(self, source, kind, *, expected_exit=0, expect_native=True, **parameters):
        self.request_number += 1
        request = self.root / f"request-{self.request_number}.json"
        output = self.root / f"audit-{self.request_number}"
        original = source.read_bytes()
        request.write_text(json.dumps({
            "schema_version": 1, "source": source.name, "kind": kind, "units": "mm", **parameters,
        }), encoding="utf-8")
        process = subprocess.run(
            [sys.executable, str(CLI), "audit", str(request), "--output", str(output)],
            capture_output=True, text=True, check=False,
        )
        result = json.loads((output / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(process.returncode, expected_exit, (process.stderr, result))
        self.assertTrue(result["source"]["unchanged"])
        self.assertEqual(source.read_bytes(), original)
        if expect_native:
            self.assertTrue(result["tools"]["freecad_version"])
        else:
            self.assertNotIn("freecad_version", result["tools"])
        return result, output

    def tetrahedron(self, name, facets=4, reverse_first=False):
        origin, x, y, z = [FreeCAD.Vector(*xyz) for xyz in [
            (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1),
        ]]
        triangles = [(origin, y, x), (origin, x, z), (origin, z, y), (x, y, z)]
        if reverse_first:
            triangles[0] = triangles[0][::-1]
        path = self.root / name
        Mesh.Mesh(triangles[:facets]).write(str(path))
        return path

    def test_closed_and_open_triangle_meshes(self):
        closed = self.tetrahedron("closed.stl")
        opened = self.tetrahedron("open.stl", facets=3)
        result, _ = self.audit(closed, "mesh")
        closed_measurements = result["before"]["$file"]
        self.assertEqual(closed_measurements["facet_count"], 4)
        self.assertTrue(closed_measurements["mesh_is_solid"])
        self.assertFalse(closed_measurements["self_intersections"])
        self.assertIn("duplicate facets", " ".join(result["unresolved_checks"]))
        result, _ = self.audit(opened, "mesh")
        self.assertEqual(result["before"]["$file"]["facet_count"], 3)
        self.assertFalse(result["before"]["$file"]["mesh_is_solid"])

    def test_orienting_mesh_copy_changes_actual_orientation(self):
        source = self.tetrahedron("reversed.stl", reverse_first=True)
        result, output = self.audit(source, "mesh", repair={"operation": "mesh-harmonize-normals"})
        self.assertTrue(result["before"]["$file"]["inconsistent_orientation"])
        self.assertFalse(result["after"]["$file"]["inconsistent_orientation"])
        candidate = Mesh.Mesh(str(output / result["repair"]["artifact"]["path"]))
        self.assertEqual(candidate.CountFacets, 4)
        self.assertFalse(candidate.hasNonUniformOrientedFacets())

    def test_native_solid_bop_and_bounded_copy(self):
        source = self.root / "solid.step"
        Part.makeBox(2, 3, 4).exportStep(str(source))
        result, output = self.audit(source, "brep", bop_check=True, repair={
            "operation": "brep-fix", "min_tolerance_mm": 1e-7,
            "precision_mm": 1e-6, "max_tolerance_mm": 1e-4,
        })
        before = result["before"]["$file"]
        self.assertEqual(before["solid_count"], 1)
        self.assertTrue(before["valid"])
        self.assertTrue(before["solids_closed"])
        self.assertTrue(before["geometry_check"]["valid"])
        self.assertAlmostEqual(before["volume_mm3"], 24.0)
        self.assertTrue(result["after"]["$file"]["valid"])
        self.assertTrue(result["repair"]["native_fix_valid"])
        self.assertEqual(result["repair"]["outcome"], "candidate_written")
        candidate = Part.read(str(output / result["repair"]["artifact"]["path"]))
        self.assertTrue(candidate.isValid())
        self.assertAlmostEqual(candidate.Volume, 24.0)

    def make_document(self):
        source = self.root / "model.FCStd"
        doc = FreeCAD.newDocument("CADSmoke")
        try:
            history = doc.addObject("Part::Feature", "History")
            history.Shape = Part.makeBox(1, 1, 1)
            tip = doc.addObject("Part::Feature", "Tip")
            tip.Shape = Part.makeBox(2, 3, 4)
            sketch = doc.addObject("Sketcher::SketchObject", "Profile")
            for start, end in [(0, 1), (1.05, 2), (5, 6), (6.05, 7)]:
                sketch.addGeometry(Part.LineSegment(FreeCAD.Vector(start, 0, 0), FreeCAD.Vector(end, 0, 0)), False)
            doc.recompute()
            doc.saveAs(str(source))
        finally:
            FreeCAD.closeDocument(doc.Name)
        return source

    def test_explicit_fcstd_selection_excludes_history(self):
        result, _ = self.audit(self.make_document(), "brep", objects=["Tip"])
        self.assertEqual(list(result["before"]), ["Tip"])
        self.assertEqual(result["before"]["Tip"]["solid_count"], 1)
        self.assertAlmostEqual(result["before"]["Tip"]["volume_mm3"], 24.0)

    def test_sketch_repair_closes_only_named_gap_and_checks_motion_limit(self):
        source = self.make_document()
        params = {"objects": ["Profile"], "sketch_coincidence_mm": 1e-6, "sketch_search_mm": 0.1}
        repair = {"operation": "sketch-coincide", "endpoints": [[0, 2], [1, 1]], "max_move_mm": 0.1}
        result, output = self.audit(source, "sketch", repair=repair, **params)
        before = result["before"]["Profile"]
        after = result["after"]["Profile"]
        self.assertEqual(len(before["nearby_pairs"]), 2)
        self.assertAlmostEqual(before["nearby_pairs"][0]["distance_mm"], 0.05)
        self.assertEqual([gap["endpoints"] for gap in after["nearby_pairs"]], [[[2, 2], [3, 1]]])
        self.assertEqual(after["constraint_count"], before["constraint_count"] + 1)
        candidate = FreeCAD.openDocument(str(output / result["repair"]["artifact"]["path"]))
        try:
            self.assertEqual(candidate.getObject("Profile").Constraints[-1].Type, "Coincident")
        finally:
            FreeCAD.closeDocument(candidate.Name)
        repair["max_move_mm"] = 0.01
        rejected, rejected_output = self.audit(source, "sketch", repair=repair, expected_exit=1, **params)
        self.assertIn("max_move_mm", " ".join(rejected["failures"]))
        self.assertEqual(rejected["repair"]["outcome"], "withheld")
        self.assertIsNone(rejected["repair"]["artifact"])
        self.assertEqual(list(rejected_output.iterdir()), [rejected_output / "result.json"])

    def test_sketch_reports_duplicate_and_overlapping_profile_lines(self):
        source = self.root / "overlap.FCStd"
        doc = FreeCAD.newDocument("SketchOverlap")
        try:
            sketch = doc.addObject("Sketcher::SketchObject", "Overlap")
            for index, (start, end) in enumerate([(0, 4), (4, 0), (1, 3), (4, 6), (0, 4)]):
                line = Part.LineSegment(FreeCAD.Vector(start, 0, 0), FreeCAD.Vector(end, 0, 0))
                sketch.addGeometry(line, index == 4)
            doc.recompute()
            doc.saveAs(str(source))
        finally:
            FreeCAD.closeDocument(doc.Name)
        result, _ = self.audit(
            source, "sketch", objects=["Overlap"],
            sketch_coincidence_mm=1e-6, sketch_search_mm=0.1,
        )
        measurements = result["before"]["Overlap"]
        self.assertEqual(measurements["construction_geometry_count"], 1)
        self.assertEqual(measurements["duplicate_line_pairs"], [[0, 1]])
        self.assertEqual(measurements["collinear_line_overlaps"], [
            {"geometry_indices": [0, 2], "overlap_mm": 2.0},
            {"geometry_indices": [1, 2], "overlap_mm": 2.0},
        ])

    def test_sketch_copy_rejects_real_external_document_link_but_audit_runs(self):
        dependency_path = self.root / "dependency.FCStd"
        dependency = FreeCAD.newDocument("Dependency")
        try:
            target = dependency.addObject("Part::Feature", "ExternalPart")
            target.Shape = Part.makeBox(2, 2, 2)
            dependency.recompute()
            dependency.saveAs(str(dependency_path))

            source = self.make_document()
            document = FreeCAD.openDocument(str(source))
            try:
                link = document.addObject("App::Link", "ExternalLink")
                link.setLink(target)
                document.recompute()
                document.save()
            finally:
                FreeCAD.closeDocument(document.Name)
        finally:
            FreeCAD.closeDocument(dependency.Name)

        original_dependency = dependency_path.read_bytes()
        params = {"objects": ["Profile"], "sketch_coincidence_mm": 1e-6, "sketch_search_mm": 0.1}
        repair = {"operation": "sketch-coincide", "endpoints": [[0, 2], [1, 1]], "max_move_mm": 0.1}
        result, output = self.audit(source, "sketch", repair=repair, expected_exit=1, expect_native=False, **params)
        self.assertIn("external document", " ".join(result["failures"]))
        self.assertIn(dependency_path.name, " ".join(result["failures"]))
        self.assertEqual(result["repair"]["outcome"], "withheld")
        self.assertEqual(list(output.iterdir()), [output / "result.json"])
        audit, _ = self.audit(source, "sketch", **params)
        self.assertEqual(len(audit["before"]["Profile"]["nearby_pairs"]), 2)
        self.assertEqual(dependency_path.read_bytes(), original_dependency)


if __name__ == "__main__":
    unittest.main(verbosity=2)
