import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'plugins/engineering-story/scripts'))


def put(root, path, content):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content)
    return {'path': path, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}


def fixture(root):
    source = {'repository': 'https://github.com/example/lab', 'commit': 'a' * 40, 'path': 'index.html'}
    nodes, cards = [], []
    for i in range(3):
        ident = f'experiment-{i}'
        image = put(root, f'images/{ident}.svg', '<svg xmlns="http://www.w3.org/2000/svg"/>')
        put(root, f'demos/{ident}.html', '<h1>Recorded interactive replay</h1>')
        put(root, f'history/stages/{ident}.html', '<h1>Experiment notebook</h1>')
        nodes.append({'id': ident, 'title': ident, 'status': 'failed' if i == 0 else 'completed',
                      'evidence_kind': 'simulation', 'software': [{'name': 'Model Tool', 'version': '1.2', 'evidence': 'Hashed run manifest'}],
                      'artifacts': [image], 'sources': [source]})
        cards.append({'node_id': ident, 'title': 'What the model revealed <test>',
                      'caption': 'Recorded model output, not physical validation.', 'why_featured': 'Clear explanation of integrated behavior.',
                      'preview': image, 'experiment_page': f'history/stages/{ident}.html',
                      'interactive': {'path': f'demos/{ident}.html', 'source': source}})
    nodes.append({'id': 'planned', 'status': 'planned', 'evidence_kind': 'planned',
                  'software': [{'name': 'Candidate Tool', 'version': None}]})
    put(root, 'history/graph.html', '<h1>Full historical evidence graph</h1>')
    put(root, 'research/registry.json', json.dumps({'nodes': nodes, 'edges': []}))
    catalog = {'schema_version': 1, 'tools': [
        {'id': 'model', 'name': 'Model Tool', 'overview': 'Physics & <robot> simulation', 'matches': ['Model Tool'], 'repository_url': 'https://github.com/example/model',
         'documentation_url': 'https://example.org/model', 'license_evidence': 'https://github.com/example/model/blob/main/LICENSE'},
        {'id': 'candidate', 'name': 'Candidate Tool', 'matches': ['Candidate Tool'], 'repository_url': 'https://github.com/example/candidate',
         'documentation_url': 'https://example.org/candidate', 'license_evidence': 'https://github.com/example/candidate/blob/main/LICENSE'}], 'excluded_software': {}}
    put(root, 'research/software.json', json.dumps(catalog))
    put(root, 'research/showcase.json', json.dumps({'schema_version': 1, 'output': 'showcase-site', 'research_graph': 'history/graph.html', 'editions': []}))
    snapshot = put(root, 'archive/first/index.html', '<h1>Frozen original homepage</h1>')
    draft = {'id': 'first', 'published_at': '2026-12-01T12:00:00Z', 'recorded_at': '2026-12-02T12:00:00Z',
             'date_evidence': 'Publication Git revision and deployment record.', 'replaces': None,
             'change_summary': 'First recoverable showcase; earlier homepage unavailable.',
             'source': source, 'homepage_snapshot': snapshot, 'assets': [], 'cards': cards}
    return draft


class ShowcaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.draft = fixture(self.root)

    def test_usage_is_derived_and_planned_tools_remain_na(self):
        from showcase import validate, record, build
        usage = validate(self.root)['usage']
        self.assertEqual(usage['model'], ['experiment-0', 'experiment-1', 'experiment-2'])
        self.assertEqual(usage['candidate'], [])
        record(self.root, self.draft)
        build(self.root)
        text = (self.root / 'showcase-site/software.html').read_text()
        self.assertIn('<th>Software</th><th>Overview</th><th>Repository / documentation</th>', text)
        self.assertIn('Physics &amp; &lt;robot&gt; simulation', text)
        self.assertIn('Overview not recorded', text)
        self.assertIn('N/A', text)
        self.assertIn('history/stages/experiment-0.html', text)
        self.assertIn('https://github.com/example/model', text)
        self.assertNotIn('>planned</a>', text)

    def test_editions_are_immutable_and_history_preserves_order(self):
        from showcase import record, build, validate
        record(self.root, self.draft)
        original = (self.root / 'research/showcases/first.json').read_bytes()
        second = copy.deepcopy(self.draft)
        second.update(id='second', replaces='first', published_at='2026-12-02T13:00:00Z', recorded_at='2026-12-02T13:00:00Z', change_summary='New integration finding.')
        second['cards'][0]['title'] = 'New finding'
        record(self.root, second)
        self.assertEqual((self.root / 'research/showcases/first.json').read_bytes(), original)
        with self.assertRaises(ValueError): record(self.root, self.draft)
        build(self.root)
        history = (self.root / 'showcase-site/history.html').read_text()
        self.assertLess(history.index('id="first"'), history.index('id="second"'))
        self.assertLess(history.index('id="showcase-history"'), history.index('id="research-history"'))
        graph = json.loads((self.root / 'showcase-site/graph.json').read_text())
        self.assertEqual(graph['edges'], [{'from': 'first', 'to': 'second', 'relation': 'replaced_by'}])
        self.assertEqual(graph['current'], 'second')
        self.assertEqual(validate(self.root)['editions'], 2)

    def test_history_does_not_reinterpret_updated_experiment_metadata(self):
        from showcase import record, build
        record(self.root, self.draft)
        registry = json.loads((self.root / 'research/registry.json').read_text())
        registry['nodes'][0]['status'] = 'superseded'
        registry['nodes'][0]['software'][0]['version'] = '2.0'
        put(self.root, 'research/registry.json', json.dumps(registry))
        build(self.root)
        edition = json.loads((self.root / 'research/showcases/first.json').read_text())
        self.assertEqual(edition['cards'][0]['experiment_snapshot']['status'], 'failed')
        self.assertEqual(edition['cards'][0]['experiment_snapshot']['software'][0]['version'], '1.2')

    def test_missing_or_unregistered_evidence_and_unsupported_counts_are_rejected(self):
        from showcase import record
        for kind in ['node', 'count', 'preview', 'source', 'interactive', 'predecessor', 'version']:
            draft = copy.deepcopy(self.draft)
            if kind == 'node': draft['cards'][0]['node_id'] = 'missing'
            if kind == 'count': draft['cards'].pop()
            if kind == 'preview': draft['cards'][0]['preview']['sha256'] = '0' * 64
            if kind == 'source': draft['source']['commit'] = 'main'
            if kind == 'interactive': draft['cards'][0]['interactive']['path'] = 'missing.html'
            if kind == 'predecessor': draft['replaces'] = 'missing'
            if kind == 'version':
                data = json.loads((self.root / 'research/registry.json').read_text())
                data['nodes'][0]['software'][0]['version'] = None
                put(self.root, 'research/registry.json', json.dumps(data))
            with self.subTest(kind=kind), self.assertRaises(ValueError): record(self.root, draft)
        self.assertEqual(json.loads((self.root / 'research/showcase.json').read_text())['editions'], [])

    def test_tampered_archive_or_asset_is_rejected(self):
        from showcase import record, validate
        record(self.root, self.draft)
        page = self.root / 'archive/first/index.html'
        page.write_text('Changed')
        with self.assertRaisesRegex(ValueError, 'hash'): validate(self.root)

    def test_changed_interactive_viewer_invalidates_old_edition(self):
        from showcase import record, validate
        record(self.root, self.draft)
        (self.root / 'demos/experiment-0.html').write_text('New mutable viewer')
        with self.assertRaisesRegex(ValueError, 'hash'): validate(self.root)

    def test_existing_unindexed_edition_is_never_deleted(self):
        from showcase import record
        destination = self.root / 'research/showcases/first.json'
        destination.parent.mkdir(parents=True)
        destination.write_text('User archive content')
        with self.assertRaises(OSError): record(self.root, self.draft)
        self.assertEqual(destination.read_text(), 'User archive content')

    def test_generated_output_cannot_be_archive_input(self):
        from showcase import record, build
        record(self.root, self.draft)
        build(self.root)
        second = copy.deepcopy(self.draft)
        second.update(id='second', replaces='first')
        path = self.root / 'showcase-site/index.html'
        second['homepage_snapshot'] = {'path': 'showcase-site/index.html', 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        with self.assertRaisesRegex(ValueError, 'generated'): record(self.root, second)

    def test_encoded_paths_cannot_hide_generated_archive_inputs(self):
        from showcase import record, build
        build(self.root)
        path = self.root / 'showcase-site/index.html'
        self.draft['homepage_snapshot'] = {'path': 'showcase%2Dsite/index.html', 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        before = path.read_bytes()
        with self.assertRaises(ValueError): record(self.root, self.draft)
        self.assertEqual(path.read_bytes(), before)

    def test_legacy_first_set_can_preserve_unmapped_historical_state(self):
        from showcase import record, build
        first = copy.deepcopy(self.draft)
        first.update(legacy_import='Original two-image set; experiment mapping cannot be recovered.', cards=[])
        record(self.root, first)
        current = copy.deepcopy(self.draft)
        current.update(id='current', replaces='first')
        record(self.root, current)
        build(self.root)
        text = (self.root / 'showcase-site/history.html').read_text()
        self.assertIn('Original two-image set', text)
        self.assertIn('Preserved homepage', text)
        self.assertIn('id="first"', text)
        later = copy.deepcopy(first)
        later.update(id='late-legacy', replaces='current')
        with self.assertRaises(ValueError): record(self.root, later)

    def test_unknown_dates_cannot_hide_contradictory_known_chronology(self):
        from showcase import record
        record(self.root, self.draft)
        second = copy.deepcopy(self.draft)
        second.update(id='second', replaces='first', published_at=None, date_evidence='Historical time unknown.')
        record(self.root, second)
        third = copy.deepcopy(self.draft)
        third.update(id='third', replaces='second', published_at='2026-11-01T00:00:00Z')
        with self.assertRaisesRegex(ValueError, 'chronology'): record(self.root, third)

    def test_catalog_requires_all_recorded_tools_and_unique_aliases(self):
        from showcase import validate
        catalog = json.loads((self.root / 'research/software.json').read_text())
        catalog['tools'][0]['matches'] = ['Other Tool']
        put(self.root, 'research/software.json', json.dumps(catalog))
        with self.assertRaisesRegex(ValueError, 'catalog'): validate(self.root)
        catalog['excluded_software']['Model Tool'] = 'Proprietary tool; intentionally excluded from open-source list.'
        put(self.root, 'research/software.json', json.dumps(catalog))
        validate(self.root)
        catalog['tools'][1]['matches'] = ['Other Tool']
        put(self.root, 'research/software.json', json.dumps(catalog))
        with self.assertRaisesRegex(ValueError, 'alias'): validate(self.root)

    def test_html_escaping_and_deterministic_output(self):
        from showcase import record, build
        record(self.root, self.draft)
        build(self.root)
        home = self.root / 'showcase-site/index.html'
        self.assertIn('&lt;test&gt;', home.read_text())
        self.assertIn('Recorded interactive demonstration', home.read_text())
        self.assertIn('Simulation', home.read_text())
        before = home.read_bytes()
        build(self.root, check=True)
        self.assertEqual(home.read_bytes(), before)
        home.write_text('Stale')
        with self.assertRaisesRegex(ValueError, 'stale'): build(self.root, check=True)

    def test_output_and_routes_cannot_escape_or_replace_user_files(self):
        from showcase import record, build
        record(self.root, self.draft)
        config = json.loads((self.root / 'research/showcase.json').read_text())
        for output in ['../outside', 'research', '.git', 'history', '.codex', 'archive', 'demos', 'images']:
            config['output'] = output
            put(self.root, 'research/showcase.json', json.dumps(config))
            with self.subTest(output=output), self.assertRaises(ValueError): build(self.root)
        config['output'] = 'showcase-site'
        put(self.root, 'research/showcase.json', json.dumps(config))
        (self.root / 'showcase-site').mkdir()
        (self.root / 'showcase-site/index.html').write_text('User content')
        with self.assertRaises(ValueError): build(self.root)
        self.assertEqual((self.root / 'showcase-site/index.html').read_text(), 'User content')

    def test_unknown_import_date_requires_disclosure(self):
        from showcase import record, build
        self.draft['published_at'] = None
        self.draft['date_evidence'] = ''
        with self.assertRaises(ValueError): record(self.root, self.draft)
        self.draft['date_evidence'] = 'Publication time unknown; first recoverable source revision.'
        record(self.root, self.draft)
        build(self.root)
        self.assertIn('Publication date unknown', (self.root / 'showcase-site/history.html').read_text())
