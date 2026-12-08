import importlib.util
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'plugins/cad-simplification/scripts/layer_proxy.py'


class LayerRequestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SCRIPT.exists():
            raise AssertionError('layer proxy capability is missing')
        spec = importlib.util.spec_from_file_location('cad_layer_proxy', SCRIPT)
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)

    def test_explicit_origin_and_positive_mm_sizes(self):
        result = self.module.validate_layer({'id': 'tray_interface',
                                          'origin_mm': [-2, 0, 5], 'size_mm': [20, 10, 3]})
        self.assertEqual(result['size_mm'], [20, 10, 3])
        self.assertEqual(result['status'], 'conceptual')

    def test_invalid_dimensions_and_identifiers_rejected(self):
        for change in [{'size_mm': [0, 10, 3]}, {'size_mm': [1, float('nan'), 3]},
                       {'origin_mm': [1, 2]}, {'size_mm': [1, True, 3]},
                       {'id': '../layer'}, {'status': 'qualified'}]:
            data = {'id': 'tray_interface', 'origin_mm': [0, 0, 0], 'size_mm': [20, 10, 3]}
            data.update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.module.validate_layer(data)

    def test_destination_collision_and_invalid_input_precede_runtime_loading(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'baseline.FCStd'
            source.write_bytes(b'preserved-source')
            layer = {'id': 'layer', 'origin_mm': [0, 0, 0], 'size_mm': [1, 2, 3]}
            with self.assertRaisesRegex(ValueError, 'new directory'):
                self.module.build(source, root, layer)
            self.assertEqual(source.read_bytes(), b'preserved-source')
            source = root / 'baseline.stl'
            source.write_bytes(b'not-an-fcstd')
            with self.assertRaisesRegex(ValueError, 'FCStd'):
                self.module.build(source, root / 'new', layer)
            self.assertFalse((root / 'new').exists())

    def test_external_documents_rejected_before_copy_or_runtime_loading(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'linked.FCStd'
            with ZipFile(source, 'w') as archive:
                archive.writestr('Document.xml', '<Document><Property type="App::PropertyXLink"><XLink file="part.FCStd"/></Property></Document>')
            original = source.read_bytes()
            with self.assertRaisesRegex(ValueError, 'external'):
                self.module.build(source, root / 'candidate', {
                    'id': 'layer', 'origin_mm': [0, 0, 0], 'size_mm': [1, 2, 3]})
            self.assertFalse((root / 'candidate').exists())
            self.assertEqual(source.read_bytes(), original)

    def test_duplicate_layer_coordinates_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'layer.json'
            source.write_text('{"id":"layer","size_mm":[1,2,3],"size_mm":[3,2,1]}')
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                self.module.read_layer(source)


if __name__ == '__main__':
    unittest.main()
