import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/cad-topology/scripts"
CLI = SCRIPTS / "geometry.py"
sys.path.insert(0, str(SCRIPTS))


class TopologyCliTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "input.obj"
        self.original = b"v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n"
        self.source.write_bytes(self.original)
        self.request = self.root / "request.json"
        self.data = {
            "schema_version": 1,
            "source": self.source.name,
            "kind": "mesh",
            "units": "mm",
        }

    def call_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(CLI), *map(str, args)],
            capture_output=True,
            text=True,
            check=False,
        )

    def audit(self, output):
        self.request.write_text(json.dumps(self.data), encoding="utf-8")
        return self.call_cli(
            "audit", self.request, "--output", output,
            "--freecad-python", self.root / "missing-python",
        )

    def test_unknown_fields_and_units_are_rejected_before_creating_output(self):
        for field, value, error in [
            ("automatic_heal", True, "automatic_heal"),
            ("units", "inch", "units"),
            ("schema_version", True, "schema_version"),
            ("kind", "solid", "kind"),
        ]:
            with self.subTest(field=field):
                self.data[field] = value
                output = self.root / "output"
                result = self.audit(output)
                self.assertEqual(result.returncode, 2)
                self.assertIn(error, result.stderr)
                self.assertFalse(output.exists())
                self.data = {
                    "schema_version": 1, "source": self.source.name,
                    "kind": "mesh", "units": "mm",
                }

    def test_fcstd_requires_explicit_unique_internal_object_names(self):
        source = self.root / "model.FCStd"
        source.touch()
        self.data.update(source=source.name, kind="brep")
        for objects in ([], ["Body", "Body"], ["Body Label"]):
            with self.subTest(objects=objects):
                self.data["objects"] = objects
                result = self.audit(self.root / "output")
                self.assertEqual(result.returncode, 2)
                self.assertIn("objects", result.stderr)

    def test_rejects_unbounded_sketch_repair(self):
        source = self.root / "model.FCStd"
        source.touch()
        self.data.update(
            source=source.name,
            kind="sketch",
            objects=["Sketch"],
            sketch_search_mm=0.25,
            sketch_coincidence_mm=0.000001,
            repair={"operation": "sketch-coincide"},
        )
        result = self.audit(self.root / "output")
        self.assertEqual(result.returncode, 2)
        self.assertIn("repair", result.stderr)

    def test_sketch_copy_preflight_withholds_external_dependencies_before_starting_runtime(self):
        source = self.root / "model.FCStd"
        self.data.update(
            source=source.name, kind="sketch", objects=["Sketch"],
            sketch_search_mm=0.1, sketch_coincidence_mm=0.000001,
            repair={"operation": "sketch-coincide", "endpoints": [[0, 2], [1, 1]], "max_move_mm": 0.1},
        )
        dependencies = [
            ('<Property type="App::PropertyXLink"><XLink file="../part.FCStd" name="Body"/></Property>', "../part.FCStd"),
            ('<Property type="App::PropertyFile"><String value="textures/grain.png"/></Property>', "textures/grain.png"),
            ('<PropertyXLink file="/design/elsewhere.FCStd"/>', "/design/elsewhere.FCStd"),
            ('<Properties>', "Document.xml"),
        ]
        for index, (element, detail) in enumerate(dependencies):
            with self.subTest(dependency=detail):
                with ZipFile(source, "w") as archive:
                    archive.writestr("Document.xml", f"<Document>{element}</Document>")
                original = source.read_bytes()
                output = self.root / f"blocked-{index}"
                command = self.audit(output)
                report = json.loads((output / "result.json").read_text(encoding="utf-8"))
                self.assertEqual(command.returncode, 1, command.stderr)
                self.assertEqual(report["status"], "failed")
                self.assertEqual(report["repair"]["outcome"], "withheld")
                self.assertIsNone(report["repair"]["artifact"])
                self.assertIsNone(report["before"])
                self.assertIn(detail, " ".join(report["failures"]))
                self.assertTrue(report["source"]["unchanged"])
                self.assertEqual(source.read_bytes(), original)
                self.assertEqual(list(output.iterdir()), [output / "result.json"])

    def test_sketch_copy_preflight_permits_internal_links_and_embedded_files(self):
        source = self.root / "model.FCStd"
        with ZipFile(source, "w") as archive:
            archive.writestr("Document.xml", """<Document>
                <Property type="App::PropertyXLink"><XLink file="" name="Body"/></Property>
                <Property type="App::PropertyFile"><String value=""/></Property>
                <Property type="App::PropertyFileIncluded"><FileIncluded file="embedded.bin"/></Property>
            </Document>""")
            archive.writestr("embedded.bin", b"embedded in the archive")
        self.data.update(
            source=source.name, kind="sketch", objects=["Sketch"],
            sketch_search_mm=0.1, sketch_coincidence_mm=0.000001,
            repair={"operation": "sketch-coincide", "endpoints": [[0, 2], [1, 1]], "max_move_mm": 0.1},
        )
        output = self.root / "output"
        command = self.audit(output)
        report = json.loads((output / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(command.returncode, 1, command.stderr)
        self.assertEqual(report["status"], "unavailable")

    def test_unavailable_runtime_records_provenance_without_geometry_results(self):
        from hashlib import sha256

        output = self.root / "output"
        command = self.audit(output)
        self.assertEqual(command.returncode, 1, command.stderr)
        result = json.loads((output / "result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["source"]["sha256"], sha256(self.original).hexdigest())
        self.assertTrue(result["source"]["unchanged"])
        self.assertIsNone(result["before"])
        self.assertIsNone(result["after"])
        self.assertTrue(result["unresolved_checks"])
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_refuses_existing_output_directory_without_touching_contents(self):
        output = self.root / "output"
        output.mkdir()
        existing = output / "result.json"
        existing.write_bytes(b"leave intact")
        result = self.audit(output)
        self.assertEqual(result.returncode, 2)
        self.assertIn("output", result.stderr)
        self.assertEqual(existing.read_bytes(), b"leave intact")
        self.assertEqual(self.source.read_bytes(), self.original)

    def test_doctor_reports_unavailable_runtime_without_audit(self):
        result = self.call_cli("doctor", "--freecad-python", self.root / "missing-python")
        self.assertEqual(result.returncode, 0, result.stderr)
        capabilities = json.loads(result.stdout)
        self.assertFalse(capabilities["freecad"]["available"])
        self.assertIn("instant_meshes", capabilities)

    def test_explicit_agent_install_is_idempotent_and_refuses_conflicts(self):
        destination = self.root / ".codex/agents/cad_geometry_specialist.toml"
        result = self.call_cli("install-agent", "--root", self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(destination.is_file())
        result = self.call_cli("install-agent", "--root", self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        destination.write_bytes(b"custom agent definition")
        result = self.call_cli("install-agent", "--root", self.root)
        self.assertEqual(result.returncode, 2)
        self.assertIn("conflict", result.stderr)
        self.assertEqual(destination.read_bytes(), b"custom agent definition")


class SketchGapTests(unittest.TestCase):
    def test_reports_close_unjoined_endpoints_and_does_not_pair_joined_ends(self):
        from geometry import sketch_gaps

        gaps = sketch_gaps({
            (0, 1): (0, 0, 0), (0, 2): (1, 0, 0),
            (1, 1): (1.05, 0, 0), (1, 2): (2, 0, 0),
            (2, 1): (2, 0, 0), (2, 2): (2, 1, 0),
            (3, 1): (2.05, 0, 0), (3, 2): (3, 0, 0),
        }, 1e-6, 0.1)
        self.assertEqual([gap["endpoints"] for gap in gaps["nearby_pairs"]], [
            [[0, 2], [1, 1]],
        ])
        self.assertAlmostEqual(gaps["nearby_pairs"][0]["distance_mm"], 0.05)
        self.assertEqual(gaps["unjoined_endpoints"], [
            [0, 1], [0, 2], [1, 1], [2, 2], [3, 1], [3, 2],
        ])


class SketchLineTests(unittest.TestCase):
    def test_distinguishes_reversed_duplicates_overlap_and_single_point_contacts(self):
        from geometry import sketch_line_conflicts

        result = sketch_line_conflicts({
            4: ((2, -1, 0), (2, 1, 0)),
            0: ((0, 0, 0), (4, 0, 0)),
            1: ((4, 0, 0), (0, 0, 0)),
            2: ((1, 0, 0), (3, 0, 0)),
            3: ((4, 0, 0), (6, 0, 0)),
        }, 1e-6)
        self.assertEqual(result["duplicate_line_pairs"], [[0, 1]])
        self.assertEqual(result["collinear_line_overlaps"], [
            {"geometry_indices": [0, 2], "overlap_mm": 2.0},
            {"geometry_indices": [1, 2], "overlap_mm": 2.0},
        ])

    def test_tolerance_controls_collinearity_and_minimum_overlap(self):
        from geometry import sketch_line_conflicts

        lines = {
            0: ((0, 0, 0), (4, 0, 0)),
            1: ((1, 0.0005, 0), (3, 0.0005, 0)),
            2: ((3.9995, 0, 0), (6, 0, 0)),
            3: ((1, 0, 0), (1.0001, 0, 0)),
        }
        result = sketch_line_conflicts(lines, 0.001)
        self.assertEqual(result["collinear_line_overlaps"], [
            {"geometry_indices": [0, 1], "overlap_mm": 2.0},
        ])
        self.assertEqual(result["short_line_indices"], [3])


class BrepRepairEvidenceTests(unittest.TestCase):
    def test_invalid_native_fix_withholds_output(self):
        from native_freecad import repair_to_copy

        class InvalidShape:
            def copy(self):
                return InvalidShape()

            def fix(self, precision, minimum, maximum):
                return False

        request = {
            "kind": "brep", "repair": {
                "operation": "brep-fix", "precision_mm": 1e-6,
                "min_tolerance_mm": 1e-7, "max_tolerance_mm": 1e-4,
            },
        }
        result = {"after": None}
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            with self.assertRaisesRegex(ValueError, "invalid B-rep"):
                repair_to_copy(InvalidShape(), None, "$file", request, {}, output, result)
            self.assertEqual(list(output.iterdir()), [])
        self.assertEqual(result["repair"]["outcome"], "withheld")
        self.assertFalse(result["repair"]["native_fix_valid"])
        self.assertIsNone(result["repair"]["artifact"])


if __name__ == "__main__":
    unittest.main()
