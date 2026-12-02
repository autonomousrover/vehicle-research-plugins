"""Synthetic fixtures test evidence contracts, not actual experiment results."""
import copy
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit
import zlib

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'plugins/research-workflow/scripts/research.py'


class VisualEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.cli('init', '--name', 'Visual fixture')
        self.cli('new', '--id', 'legacy', '--title', 'Legacy', '--stage', 'simulation')
        self.registry = self.read('registry')
        self.node = self.registry['nodes'][0]

    def cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(CLI), '--root', str(self.root), *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def read(self, name):
        return json.loads((self.root / f'research/{name}.json').read_text())

    def save(self):
        (self.root / 'research/registry.json').write_text(json.dumps(self.registry))

    def policy(self, legacy_ids=None, required_ids=None):
        project = self.read('project')
        project['visual_policy'] = {'schema_version': 1, 'legacy_ids': legacy_ids or [],
                                    'required_ids': required_ids or []}
        (self.root / 'research/project.json').write_text(json.dumps(project))

    def artifact(self, name, content):
        path = 'research/' + name
        (self.root / path).write_bytes(content)
        self.node['artifacts'].append({'path': path, 'sha256': hashlib.sha256(content).hexdigest(),
                                       'description': 'Synthetic ' + name})
        return path

    def finished(self):
        self.node.update(status='completed', evidence_kind='simulation',
                         software=[{'name': 'Original simulator', 'version': '2.1',
                                    'role': 'simulation', 'evidence': 'Historical manifest'}],
                         sources=[{'repository': 'https://github.com/example/lab',
                                   'commit': 'a' * 40, 'path': 'old/run.py'}])
        return self.artifact('raw.csv', b'time_s,value\n0,1\n')

    def visuals(self):
        raw = self.finished()
        def chunk(kind, data):
            return struct.pack('!I', len(data)) + kind + data + struct.pack('!I', zlib.crc32(kind + data))
        png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('!2I5B', 1, 1, 8, 2, 0, 0, 0)) +
               chunk(b'IDAT', zlib.compress(b'\0\xff\xff\xff')) + chunk(b'IEND', b''))
        figure = self.artifact('figure.svg', b'<svg xmlns="http://www.w3.org/2000/svg"><text y="15">Synthetic fixture</text></svg>')
        screenshot = self.artifact('screen.png', png)
        self.node['visuals'] = [
            {'kind': 'figure', 'artifact': figure, 'alt': 'Synthetic plot',
             'caption': 'Synthetic value over time (s); not experimental evidence.', 'raw_artifacts': [raw]},
            {'kind': 'screenshot', 'artifact': screenshot, 'alt': 'Synthetic screen fixture',
             'caption': 'Synthetic capture metadata fixture.', 'raw_artifacts': [raw],
             'capture': {'source': {'repository': 'https://github.com/example/lab',
                                    'commit': 'b' * 40, 'path': 'reports/replay.html'},
                         'captured_at': '2026-12-01T10:00:00Z',
                         'tool': {'name': 'Fixture browser', 'version': '9.0'},
                         'method': 'browser-screenshot', 'context': 'Recorded replay, no new simulation'}}]

    def test_legacy_compatibility_and_read_only_gap_audit(self):
        self.finished()
        self.save()
        before = (self.root / 'research/registry.json').read_bytes()
        self.cli('build')
        report = json.loads(self.cli('visual-audit').stdout)
        self.assertEqual(report['nodes'][0]['missing'], ['figure', 'screenshot'])
        self.assertFalse(report['nodes'][0]['required'])
        self.assertEqual(before, (self.root / 'research/registry.json').read_bytes())

    def test_policy_gates_selected_and_all_new_ids_without_backdating(self):
        self.finished()
        self.save()
        self.policy(['legacy'])
        self.cli('build')
        self.policy(['legacy'], ['legacy'])
        self.assertIn('figure and screenshot', self.cli('build', ok=False).stderr)
        self.policy(['legacy'])
        self.cli('new', '--id', 'future', '--title', 'Future', '--stage', 'simulation')
        data = self.read('registry')
        future = copy.deepcopy(self.node)
        future.update(id='future', title='Future', notebook='research/notebooks/future.md',
                      created_at='2000-01-01T00:00:00Z')
        data['nodes'][1] = future
        self.registry = data
        self.save()
        self.assertIn('future', self.cli('build', ok=False).stderr)

    def test_visuals_render_inline_with_full_size_raw_and_distinct_capture_provenance(self):
        self.visuals()
        self.save()
        self.policy()
        self.cli('build')
        stage = self.root / 'research-site/stages/legacy.html'
        page = stage.read_text()
        self.assertIn('<figure>', page)
        self.assertIn('<figcaption>', page)
        self.assertIn('alt="Synthetic plot"', page)
        self.assertIn('Full-size image', page)
        self.assertIn('Raw evidence', page)
        self.assertIn('/blob/' + 'b' * 40 + '/reports/replay.html', page)
        self.assertIn('2026-12-01T10:00:00Z', page)
        self.assertIn('Fixture browser', page)
        self.assertIn('Original simulator', page)
        self.assertIn('2.1', page)
        self.assertEqual(self.read('registry')['nodes'][0]['sources'], self.node['sources'])
        class Links(HTMLParser):
            def handle_starttag(parser, tag, attrs):
                for key, value in attrs:
                    if key in ('href', 'src') and not urlsplit(value).scheme:
                        self.assertTrue((stage.parent / unquote(urlsplit(value).path)).is_file(), value)
        Links().feed(page)
        before = page
        self.cli('build')
        self.assertEqual(before, stage.read_text())

    def test_planned_page_shows_labeled_diagram_and_rejects_result_visuals(self):
        self.save()
        self.policy()
        self.cli('build')
        page = (self.root / 'research-site/stages/legacy.html').read_text()
        self.assertIn('Planned experiment diagram', page)
        self.assertIn('No execution or measured results', page)
        self.visuals()
        self.node.update(status='planned', evidence_kind='planned')
        self.save()
        self.assertIn('planned', self.cli('validate', ok=False).stderr)

    def test_planned_diagram_names_actual_question_prerequisite_and_next_action(self):
        self.cli('new', '--id', 'next-stage', '--title', 'Next stage', '--stage', 'design',
                 '--after', 'legacy', '--question', 'Will the new board fit?')
        self.registry = self.read('registry')
        self.registry['nodes'][1]['next_steps'] = 'Measure enclosure clearance.'
        self.save()
        self.cli('build')
        page = (self.root / 'research-site/stages/next-stage.html').read_text()
        svg = page.split('<svg', 1)[1].split('</svg>', 1)[0]
        self.assertIn('Will the new board fit?', svg)
        self.assertIn('Legacy', svg)
        self.assertIn('Measure enclosure', svg)

    def test_terminal_documentation_has_context_diagram_and_explicit_result_visual_gap(self):
        self.cli('new', '--id', 'reference', '--title', 'Archived design reference', '--stage', 'research',
                 '--after', 'legacy', '--question', 'Which enclosure margin is documented?')
        self.registry = self.read('registry')
        self.registry['nodes'][1].update(status='completed', evidence_kind='documentation',
            outcome='The archived reference specifies a two millimeter clearance.')
        self.save()
        self.cli('build')
        page = (self.root / 'research-site/stages/reference.html').read_text()
        self.assertIn('<svg', page)
        svg = page.split('<svg', 1)[1].split('</svg>', 1)[0]
        self.assertIn('Documentation context diagram', svg)
        self.assertIn('Which enclosure margin is documented?', svg)
        self.assertIn('Legacy', svg)
        self.assertIn('two millimeter clearance', svg)
        self.assertIn('No result figure or screenshot recorded', page)
        self.assertIn('no experiment result evidence', page)
        self.assertNotIn('<img', page)

    def test_legacy_visual_backfill_before_policy_activation_preserves_strict_gate(self):
        self.visuals()
        visuals = copy.deepcopy(self.node['visuals'])
        self.node.pop('visuals')
        self.save()
        self.cli('new', '--id', 'legacy-two', '--title', 'Legacy two', '--stage', 'simulation')
        self.registry = self.read('registry')
        self.registry['nodes'][1].update(copy.deepcopy(self.node))
        self.registry['nodes'][1].update(id='legacy-two', title='Legacy two',
                                        notebook='research/notebooks/legacy-two.md')
        self.save()
        patch = self.root / 'visual-patch.json'
        patch.write_text(json.dumps({'visuals': visuals}))
        ids = ['legacy', 'legacy-two']
        self.policy(ids, ids)
        self.cli('amend', '--id', 'legacy', '--patch', str(patch), ok=False)
        # Backfill under the legacy exemption, then activate all selected requirements.
        self.policy(ids)
        for ident in ids:
            self.cli('amend', '--id', ident, '--patch', str(patch))
        self.policy(ids, ids)
        self.cli('build')

    def test_invalid_visual_contracts_rejected(self):
        self.visuals()
        original = copy.deepcopy(self.node['visuals'])
        cases = [lambda v: v[0].update(kind='photo'),
                 lambda v: v[0].update(alt=''),
                 lambda v: v[0].update(artifact='research/no-file.png'),
                 lambda v: v[0].update(raw_artifacts=['research/no-file.csv']),
                 lambda v: v[1]['capture']['source'].update(commit='main'),
                 lambda v: v[1]['capture'].update(captured_at='2026-12-01'),
                 lambda v: v[1]['capture'].update(method='synthetic-image'),
                 lambda v: v[1]['capture']['tool'].update(version='latest'),
                 lambda v: v[1].pop('capture'),
                 lambda v: v[1].update(artifact='research/figure.svg'),
                 lambda v: v[0].update(raw_artifacts=[])]
        for mutation in cases:
            with self.subTest(mutation=mutation):
                self.node['visuals'] = copy.deepcopy(original)
                mutation(self.node['visuals'])
                self.save()
                self.cli('validate', ok=False)

    def test_remote_visual_uses_pinned_raw_url(self):
        self.visuals()
        self.node['artifacts'][1].update(repository='https://github.com/example/lab', commit='c' * 40)
        self.save()
        self.cli('build')
        page = (self.root / 'research-site/stages/legacy.html').read_text()
        self.assertIn('src="https://raw.githubusercontent.com/example/lab/' + 'c' * 40 + '/research/figure.svg"', page)
        (self.root / 'research/figure.svg').unlink()
        self.cli('build')
        (self.root / 'research/screen.png').write_bytes(b'changed')
        self.assertIn('hash', self.cli('validate', ok=False).stderr)

    def test_old_remote_visual_ignores_new_working_results_at_same_path(self):
        self.visuals()
        artifact = self.node['artifacts'][1]
        original_hash = artifact['sha256']
        artifact.update(repository='https://github.com/example/lab', commit='c' * 40)
        (self.root / artifact['path']).write_bytes(b'new run has overwritten the working result')
        self.save()
        self.cli('build')
        page = (self.root / 'research-site/stages/legacy.html').read_text()
        self.assertIn('https://raw.githubusercontent.com/example/lab/' + 'c' * 40 + '/research/figure.svg', page)
        self.assertEqual(self.read('registry')['nodes'][0]['artifacts'][1]['sha256'], original_hash)

    def test_explicit_remote_visual_mirror_is_checked_against_immutable_hash(self):
        self.visuals()
        artifact = self.node['artifacts'][1]
        artifact.update(repository='https://github.com/example/lab', commit='c' * 40,
                        local_mirror='research/pinned-figure.svg')
        mirror = self.root / artifact['local_mirror']
        mirror.write_bytes((self.root / artifact['path']).read_bytes())
        self.save()
        self.cli('validate')
        mirror.write_bytes(b'corrupt explicit mirror')
        self.assertIn('mirror', self.cli('validate', ok=False).stderr)
        mirror.unlink()
        self.assertIn('mirror', self.cli('validate', ok=False).stderr)

    def test_screenshot_cannot_reuse_the_result_figure_to_satisfy_both_requirements(self):
        self.visuals()
        # A renamed plot must not count as the separate actual screenshot deliverable.
        self.node['visuals'][0]['artifact'] = self.node['visuals'][1]['artifact']
        self.save()
        self.policy()
        self.assertIn('distinct', self.cli('build', ok=False).stderr)

    def test_unexposed_capture_tool_version_is_explicit_not_fabricated(self):
        self.visuals()
        self.node['visuals'][1]['capture']['tool'].update(version=None,
            unknown_reason='CUA does not expose browser engine/API version')
        self.save()
        self.policy()
        self.cli('build')
        page = (self.root / 'research-site/stages/legacy.html').read_text()
        self.assertIn('CUA does not expose', page)
        self.node['visuals'][1]['capture']['tool'].pop('unknown_reason')
        self.save()
        self.cli('validate', ok=False)

    def test_malformed_policy_cannot_silently_disable_gate(self):
        for policy in [True, {}, {'schema_version': 2, 'legacy_ids': [], 'required_ids': []},
                       {'schema_version': 1, 'legacy_ids': 'all', 'required_ids': []},
                       {'schema_version': 1, 'legacy_ids': ['missing'], 'required_ids': []}]:
            project = self.read('project')
            project['visual_policy'] = policy
            (self.root / 'research/project.json').write_text(json.dumps(project))
            self.cli('validate', ok=False)


if __name__ == '__main__':
    unittest.main()
