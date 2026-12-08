"""Actual native test; deliberately not discovered without a FreeCAD runtime."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import FreeCAD as App
import Part

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    'layer_proxy', ROOT / 'plugins/cad-simplification/scripts/layer_proxy.py')
layer_proxy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(layer_proxy)


class NativeLayerTests(unittest.TestCase):
    def test_external_native_link_is_rejected_without_relocating_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            part = App.newDocument('LinkedPartFixture')
            assembly = App.newDocument('LinkedAssemblyFixture')
            try:
                box = part.addObject('Part::Feature', 'Controller')
                box.Shape = Part.makeBox(2, 3, 4)
                part.recompute()
                part.saveAs(str(root / 'part.FCStd'))
                source = root / 'assembly.FCStd'
                assembly.saveAs(str(source))
                link = assembly.addObject('App::Link', 'ControllerLink')
                link.LinkedObject = box
                assembly.recompute()
                assembly.saveAs(str(source))
            finally:
                App.closeDocument(assembly.Name)
                App.closeDocument(part.Name)
            original = source.read_bytes()
            with self.assertRaisesRegex(ValueError, 'external'):
                layer_proxy.build(source, root / 'candidate', {
                    'id': 'layer', 'origin_mm': [0, 0, 0], 'size_mm': [1, 1, 1]})
            self.assertFalse((root / 'candidate').exists())
            self.assertEqual(source.read_bytes(), original)

    def test_adds_real_conceptual_geometry_and_preserves_baseline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            baseline = root / 'baseline.FCStd'
            document = App.newDocument('BaselineLayerFixture')
            box = document.addObject('Part::Feature', 'Controller')
            box.Shape = Part.makeBox(10, 10, 5)
            document.recompute()
            document.saveAs(str(baseline))
            App.closeDocument(document.Name)
            before = hashlib.sha256(baseline.read_bytes()).hexdigest()
            result = layer_proxy.build(baseline, root / 'candidate', {
                'id': 'interface_layer', 'origin_mm': [15, 0, 0], 'size_mm': [3, 10, 5]})
            self.assertEqual(result['status'], 'conceptual')
            self.assertEqual(result['source_sha256'], before)
            self.assertEqual(hashlib.sha256(baseline.read_bytes()).hexdigest(), before)
            candidate = App.openDocument(str(root / 'candidate/candidate.FCStd'))
            try:
                self.assertAlmostEqual(candidate.getObject('Controller').Shape.Volume, 500)
                layer = candidate.getObject('interface_layer')
                self.assertAlmostEqual(layer.Shape.Volume, 150)
                self.assertAlmostEqual(layer.Placement.Base.x, 15)
                self.assertEqual(layer.SimplificationStatus, 'conceptual')
                self.assertTrue(layer.Shape.isValid())
                self.assertEqual(layer.Shape.common(candidate.getObject('Controller').Shape).Volume, 0)
            finally:
                App.closeDocument(candidate.Name)
            saved = json.loads((root / 'candidate/layer-report.json').read_text())
            self.assertFalse(saved['promotion_authorized'])
            with self.assertRaises(ValueError):
                layer_proxy.build(baseline, root / 'candidate', {
                    'id': 'other', 'origin_mm': [0, 0, 0], 'size_mm': [1, 1, 1]})


if __name__ == '__main__':
    unittest.main()
