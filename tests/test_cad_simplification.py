import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'plugins/cad-simplification'
SCRIPT = PLUGIN / 'scripts/compare.py'


def fixture():
    checks = {name: {'status': 'pass', 'evidence': ['review/checked.json']}
              for name in ['geometry_validity', 'clearance', 'electrical_ratings',
                           'assembly_access']}
    model = {
        'id': 'baseline', 'stage': 'specified',
        'model_artifact': {'path': 'baseline.step', 'sha256': 'a' * 64},
        'inventory_complete': True, 'interfaces_complete': True,
        'accounting_evidence': ['review/bom.csv', 'review/interfaces.json'],
        'inventory': [{'id': 'controller', 'description': 'Controller',
                       'quantity': 1, 'category': 'component', 'evidence': 'bom.csv'},
                      {'id': 'fasteners', 'description': 'Baseline fasteners',
                       'quantity': 19, 'category': 'fastener', 'evidence': 'bom.csv'}],
        'metrics': {'wire_length_mm': 1000, 'terminations': 30,
                    'installed_parts': 20, 'mass_g': 500, 'cost_usd': 100,
                    'envelope_volume_mm3': 10000, 'assembly_steps': 12,
                    'service_disconnects': 8, 'display_triangles': 100000},
        'checks': checks,
    }
    alternative = copy.deepcopy(model)
    alternative.update(id='alternative', layer={
        'kind': 'connector-panel', 'description': 'Removable tray boundary',
        'status': 'specified', 'evidence': ['review/panel-drawing.pdf'],
        'inventory_ids': ['panel', 'panel-connectors', 'panel-wire', 'panel-fasteners'],
        'interfaces_changed': True,
        'connection_changes': [{'id': 'panel-power', 'from_endpoint': 'supply:out',
            'to_endpoint': 'controller:power', 'inventory_ids': ['panel-connectors', 'panel-wire'],
            'wire_length_mm': 150, 'terminations': 4, 'evidence': ['review/power-map.json']}],
    })
    alternative['model_artifact'] = {'path': 'alternative.step', 'sha256': 'b' * 64}
    alternative['metrics'].update(wire_length_mm=700, mass_g=520, cost_usd=105,
                                  installed_parts=26)
    alternative['inventory'].append({'id': 'panel', 'description': 'Panel only',
                                    'quantity': 1, 'category': 'mount', 'evidence': 'bom.csv'})
    for name, quantity, category in [('panel-connectors', 2, 'connector'),
                                     ('panel-wire', 1, 'wire'), ('panel-fasteners', 2, 'fastener')]:
        alternative['inventory'].append({'id': name, 'description': name,
                                         'quantity': quantity, 'category': category, 'evidence': 'bom.csv'})
    return {
        'schema_version': 1, 'baseline': model, 'alternative': alternative,
        'equivalence': {name: {'status': 'pass', 'evidence': ['review/equivalence.json']}
                        for name in ['functional', 'electrical']},
        'required_checks': list(checks),
        'objectives': {'wire_length_mm': {'minimum_improvement': 100}},
        'regression_budgets': {name: 0 for name in model['metrics']
                               if name != 'display_triangles'},
    }


class ComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SCRIPT.exists():
            raise AssertionError('cad-simplification comparison capability is missing')
        spec = importlib.util.spec_from_file_location('cad_comparison', SCRIPT)
        cls.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.module)

    def beneficial(self):
        data = fixture()
        data['regression_budgets'].update(mass_g=25, cost_usd=10, installed_parts=6)
        return data

    def test_complete_beneficial_candidate_is_for_development_only(self):
        data = self.beneficial()
        before = copy.deepcopy(data)
        report = self.module.compare(data)
        self.assertEqual(report['recommendation'], 'develop-alternative')
        self.assertEqual(report['deltas']['wire_length_mm'], -300)
        self.assertEqual(report['verification_scope'], 'supplied-manifest-only')
        self.assertFalse(report['promotion_authorized'])
        self.assertEqual(data, before)

    def test_proxy_hiding_hardware_is_insufficient(self):
        data = self.beneficial()
        data['alternative'].update(stage='conceptual', inventory_complete=False)
        data['alternative']['layer']['status'] = 'conceptual'
        self.assertEqual(self.module.compare(data)['recommendation'], 'insufficient-evidence')

    def test_failed_function_and_physical_gates_keep_baseline(self):
        for target in ['equivalence', 'checks']:
            with self.subTest(target=target):
                data = self.beneficial()
                gate = (data['equivalence']['functional'] if target == 'equivalence'
                        else data['alternative']['checks']['clearance'])
                gate['status'] = 'fail'
                self.assertEqual(self.module.compare(data)['recommendation'], 'keep-baseline')

    def test_unknown_gates_and_unsubstantiated_passes_stay_unknown(self):
        for change in ['missing', 'unknown', 'no-evidence']:
            data = self.beneficial()
            if change == 'missing':
                del data['alternative']['checks']['clearance']
            elif change == 'unknown':
                data['alternative']['checks']['clearance']['status'] = 'unknown'
            else:
                data['alternative']['checks']['clearance']['evidence'] = []
            self.assertEqual(self.module.compare(data)['recommendation'], 'insufficient-evidence')

    def test_all_engineering_tradeoffs_need_explicit_budgets(self):
        data = fixture()
        self.assertEqual(self.module.compare(data)['recommendation'], 'keep-baseline')
        data = self.beneficial()
        del data['regression_budgets']['mass_g']
        self.assertEqual(self.module.compare(data)['recommendation'], 'insufficient-evidence')

    def test_missing_untargeted_metric_prevents_a_hidden_tradeoff(self):
        data = self.beneficial()
        data['alternative']['metrics']['terminations'] = None
        self.assertEqual(self.module.compare(data)['recommendation'], 'insufficient-evidence')

    def test_display_only_improvement_is_not_an_engineering_objective(self):
        data = self.beneficial()
        data['objectives'] = {'display_triangles': {'minimum_improvement': 1}}
        with self.assertRaisesRegex(ValueError, 'objective'):
            self.module.compare(data)

    def test_no_material_benefit_keeps_baseline(self):
        data = self.beneficial()
        data['alternative']['metrics']['wire_length_mm'] = 950
        self.assertEqual(self.module.compare(data)['recommendation'], 'keep-baseline')

    def test_baseline_unknown_does_not_become_an_acceptance_reference(self):
        data = self.beneficial()
        data['baseline']['checks']['geometry_validity']['status'] = 'unknown'
        self.assertEqual(self.module.compare(data)['recommendation'], 'insufficient-evidence')

    def test_nonfinite_negative_boolean_and_fractional_counts_rejected(self):
        for metric, value in [('mass_g', float('nan')), ('mass_g', float('inf')),
                              ('mass_g', -1), ('mass_g', True), ('terminations', 1.5)]:
            data = self.beneficial()
            data['alternative']['metrics'][metric] = value
            with self.subTest(metric=metric, value=value), self.assertRaises(ValueError):
                self.module.compare(data)

    def test_duplicate_part_ids_and_zero_quantities_rejected(self):
        for change in ['duplicate', 'zero']:
            data = self.beneficial()
            if change == 'duplicate':
                data['alternative']['inventory'].append(data['alternative']['inventory'][0])
            else:
                data['alternative']['inventory'][0]['quantity'] = 0
            with self.assertRaises(ValueError):
                self.module.compare(data)

    def test_inventory_count_cannot_hide_added_hardware(self):
        data = self.beneficial()
        data['alternative']['metrics']['installed_parts'] = 10
        with self.assertRaisesRegex(ValueError, 'inventory'):
            self.module.compare(data)

    def test_layer_hardware_and_connection_accounting_must_exist(self):
        for change in ['no-hardware', 'no-connections', 'unaccounted-wire']:
            data = self.beneficial()
            if change == 'no-hardware':
                data['alternative']['inventory'] = copy.deepcopy(data['baseline']['inventory'])
                data['alternative']['metrics']['installed_parts'] = 20
            elif change == 'no-connections':
                data['alternative']['layer']['connection_changes'] = []
            else:
                data['alternative']['layer']['connection_changes'][0]['wire_length_mm'] = 800
            with self.subTest(change=change):
                self.assertEqual(self.module.compare(data)['recommendation'], 'insufficient-evidence')

    def test_any_supplied_failed_check_blocks_development(self):
        data = self.beneficial()
        data['alternative']['checks']['bend_radius'] = {'status': 'fail', 'evidence': ['bend-report.json']}
        report = self.module.compare(data)
        self.assertEqual(report['recommendation'], 'keep-baseline')
        self.assertTrue(any('bend_radius' in failure for failure in report['failed_checks']))

    def test_partial_connection_measurements_remain_unknown(self):
        for name in ['wire_length_mm', 'terminations', 'from_endpoint', 'to_endpoint', 'id']:
            data = self.beneficial()
            data['alternative']['layer']['connection_changes'][0][name] = None
            with self.subTest(name=name):
                self.assertEqual(self.module.compare(data)['recommendation'], 'insufficient-evidence')

    def test_decimal_equality_and_nearby_thresholds(self):
        data = self.beneficial()
        data['baseline']['metrics']['cost_usd'] = 0.30
        data['alternative']['metrics']['cost_usd'] = 0.40
        data['regression_budgets']['cost_usd'] = 0.10
        self.assertEqual(self.module.compare(data)['recommendation'], 'develop-alternative')
        data['alternative']['metrics']['cost_usd'] = 0.40001
        self.assertEqual(self.module.compare(data)['recommendation'], 'keep-baseline')
        data = self.beneficial()
        data['baseline']['metrics']['wire_length_mm'] = 0.30
        data['alternative']['metrics']['wire_length_mm'] = 0.20
        data['alternative']['layer']['connection_changes'][0]['wire_length_mm'] = 0.1
        data['objectives']['wire_length_mm']['minimum_improvement'] = 0.10
        self.assertEqual(self.module.compare(data)['recommendation'], 'develop-alternative')
        data['alternative']['metrics']['wire_length_mm'] = 0.20001
        self.assertEqual(self.module.compare(data)['recommendation'], 'keep-baseline')

    def test_duplicate_json_gate_keys_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'duplicate.json'
            source.write_text('{"schema_version":1,"schema_version":1}')
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                self.module.write_comparison(source, Path(directory) / 'output')
            self.assertFalse((Path(directory) / 'output').exists())

    def test_core_checks_cannot_be_removed(self):
        data = self.beneficial()
        data['required_checks'] = ['geometry_validity']
        with self.assertRaises(ValueError):
            self.module.compare(data)

    def test_invalid_state_or_source_hash_rejected(self):
        for change in ['status', 'hash', 'same-id']:
            data = self.beneficial()
            if change == 'status':
                data['equivalence']['electrical']['status'] = 'yes'
            elif change == 'hash':
                data['baseline']['model_artifact']['sha256'] = 'not-a-hash'
            else:
                data['alternative']['id'] = data['baseline']['id']
            with self.assertRaises(ValueError):
                self.module.compare(data)

    def test_cli_checks_model_hashes_and_refuses_output_collisions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = self.beneficial()
            for key in ['baseline', 'alternative']:
                model = root / data[key]['model_artifact']['path']
                model.write_bytes(key.encode())
                data[key]['model_artifact']['sha256'] = hashlib.sha256(model.read_bytes()).hexdigest()
            source = root / 'comparison.json'
            source.write_text(json.dumps(data))
            original = source.read_bytes()
            command = [sys.executable, '-B', str(SCRIPT), 'compare', str(source)]
            result = subprocess.run(command + ['--output', str(root / 'first')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result2 = subprocess.run(command + ['--output', str(root / 'second')], capture_output=True, text=True)
            self.assertEqual(result2.returncode, 0, result2.stderr)
            self.assertEqual((root / 'first/report.json').read_bytes(), (root / 'second/report.json').read_bytes())
            self.assertIn('develop-alternative', (root / 'first/report.md').read_text())
            self.assertEqual(source.read_bytes(), original)
            replay = subprocess.run([
                sys.executable, '-B', str(SCRIPT), 'compare', str(root / 'first/replay.json'),
                '--output', str(root / 'replay')], capture_output=True, text=True)
            self.assertEqual(replay.returncode, 0, replay.stderr)
            self.assertEqual(json.loads(replay.stdout)['recommendation'], 'develop-alternative')
            collision = subprocess.run(command + ['--output', str(root / 'first')], capture_output=True, text=True)
            self.assertNotEqual(collision.returncode, 0)
            (root / 'baseline.step').write_bytes(b'changed')
            mismatch = subprocess.run(command + ['--output', str(root / 'third')], capture_output=True, text=True)
            self.assertNotEqual(mismatch.returncode, 0)
            self.assertFalse((root / 'third').exists())

    def test_role_installation_preserves_conflicting_definition(self):
        with tempfile.TemporaryDirectory() as directory:
            command = [sys.executable, '-B', str(SCRIPT), 'install-agent', '--root', directory]
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            repeat = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(repeat.returncode, 0, repeat.stderr)
            role = Path(directory) / '.codex/agents/assembly_simplification_specialist.toml'
            role.write_text('local-customization')
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(role.read_text(), 'local-customization')

    def test_role_installer_requires_existing_project(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'typo'
            with self.assertRaises((ValueError, OSError)):
                self.module.install_agent(root)
            self.assertFalse(root.exists())


if __name__ == '__main__':
    unittest.main()
