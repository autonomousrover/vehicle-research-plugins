import copy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'plugins/research-workflow/scripts/research.py'


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def run_cli(self, *args, ok=True):
        result = subprocess.run([sys.executable, str(CLI), '--root', str(self.root), *args],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def init(self):
        self.run_cli('init', '--name', 'Test research')

    def registry(self):
        return json.loads((self.root / 'research/registry.json').read_text())

    def save(self, data):
        (self.root / 'research/registry.json').write_text(json.dumps(data))

    def add(self, name='first', *extra):
        self.run_cli('new', '--id', name, '--title', name.title(), '--stage', 'simulation', *extra)

    def completed(self):
        self.init()
        self.add()
        data = self.registry()
        node = data['nodes'][0]
        node.update(status='completed', evidence_kind='simulation',
                    question='Does the synthetic test conserve energy?',
                    outcome='Synthetic fixture only; no physical validation.',
                    software=[{'name': 'Test simulator', 'version': '1.2.3',
                               'role': 'simulation', 'evidence': 'Synthetic unit-test fixture'}],
                    sources=[{'repository': 'https://github.com/example/lab',
                              'commit': 'a' * 40, 'path': 'run.py'}])
        node['artifacts'] = [{'path': 'research/raw.txt', 'sha256': '0' * 64,
                              'description': 'Synthetic trace'}]
        import hashlib
        (self.root / 'research/raw.txt').write_text('synthetic result\n')
        node['artifacts'][0]['sha256'] = hashlib.sha256(b'synthetic result\n').hexdigest()
        self.save(data)
        return data

    def test_init_new_build_and_determinism(self):
        self.init()
        self.add()
        self.add('second', '--after', 'first')
        self.run_cli('validate')
        self.run_cli('build')
        output = self.root / 'research-site'
        before = {str(p.relative_to(output)): p.read_bytes() for p in output.rglob('*') if p.is_file()}
        self.run_cli('build')
        after = {str(p.relative_to(output)): p.read_bytes() for p in output.rglob('*') if p.is_file()}
        self.assertEqual(before, after)
        page = (output / 'stages/second.html').read_text()
        self.assertIn('first.html', page)
        self.assertIn('Software and versions', page)
        self.assertIn('Hypothesis', page)
        self.assertIn('marker-end=', (output / 'graph.html').read_text())
        self.assertIn('stages/second.html', (output / 'graph.html').read_text())
        self.assertIn('first', (output / 'graph.mmd').read_text())
        self.assertEqual(len((self.root / 'research/events.jsonl').read_text().splitlines()), 2)

    def test_existing_project_and_notebook_not_overwritten(self):
        self.init()
        original = (self.root / 'research/project.json').read_bytes()
        self.run_cli('init', '--name', 'Other', ok=False)
        self.assertEqual(original, (self.root / 'research/project.json').read_bytes())
        self.add()
        original = (self.root / 'research/notebooks/first.md').read_bytes()
        self.run_cli('new', '--id', 'first', '--title', 'Duplicate', '--stage', 'concept', ok=False)
        self.assertEqual(original, (self.root / 'research/notebooks/first.md').read_bytes())

    def test_completed_requires_version_source_and_artifact(self):
        data = self.completed()
        self.run_cli('validate')
        for field, value in [('software', []), ('sources', []), ('artifacts', [])]:
            broken = copy.deepcopy(data)
            broken['nodes'][0][field] = value
            self.save(broken)
            self.assertIn(field, self.run_cli('validate', ok=False).stderr)
        broken = copy.deepcopy(data)
        broken['nodes'][0]['software'][0]['version'] = 'latest'
        self.save(broken)
        self.assertIn('version', self.run_cli('validate', ok=False).stderr)
        broken = copy.deepcopy(data)
        broken['nodes'][0]['sources'][0]['commit'] = 'main'
        self.save(broken)
        self.assertIn('commit', self.run_cli('validate', ok=False).stderr)

    def test_failed_experiment_is_preserved_and_validated(self):
        data = self.completed()
        data['nodes'][0]['status'] = 'failed'
        self.save(data)
        self.run_cli('build')
        self.assertIn('failed', (self.root / 'research-site/stages/first.html').read_text())

    def test_cycle_and_dangling_edges_rejected(self):
        self.init()
        self.add()
        self.add('second', '--after', 'first')
        data = self.registry()
        data['edges'].append({'from': 'second', 'to': 'first', 'relation': 'informs', 'rationale': 'cycle'})
        self.save(data)
        self.assertIn('cycle', self.run_cli('validate', ok=False).stderr)
        data['edges'][-1]['to'] = 'missing'
        self.save(data)
        self.assertIn('missing', self.run_cli('validate', ok=False).stderr)

    def test_unknown_predecessor_does_not_create_partial_record(self):
        self.init()
        self.run_cli('new', '--id', 'bad', '--title', 'Bad', '--stage', 'simulation', '--after', 'missing', ok=False)
        self.assertFalse((self.root / 'research/notebooks/bad.md').exists())
        self.assertEqual(self.registry()['nodes'], [])

    def test_orphans_links_and_artifact_hashes(self):
        self.init()
        self.add()
        notebook = self.root / 'research/notebooks/first.md'
        notebook.write_text(notebook.read_text() + '\n[Missing](missing.csv)\n')
        self.assertIn('link', self.run_cli('validate', ok=False).stderr)
        notebook.write_text(notebook.read_text().replace('[Missing](missing.csv)', ''))
        (self.root / 'research/notebooks/orphan.md').write_text('# Unregistered')
        self.assertIn('unregistered', self.run_cli('validate', ok=False).stderr)

    def test_artifact_tampering_rejected(self):
        self.completed()
        (self.root / 'research/raw.txt').write_text('changed')
        self.assertIn('hash', self.run_cli('validate', ok=False).stderr)

    def test_path_escape_and_unsafe_url_rejected(self):
        self.init()
        self.add()
        data = self.registry()
        data['nodes'][0]['notebook'] = '../outside.md'
        self.save(data)
        self.assertIn('path', self.run_cli('validate', ok=False).stderr)
        data['nodes'][0]['notebook'] = 'research/notebooks/first.md'
        data['nodes'][0]['parts'] = [{'name': 'Part', 'revision': 'A',
                                     'product_url': 'javascript:alert(1)', 'manual_url': 'https://example.com/manual'}]
        self.save(data)
        self.assertIn('URL', self.run_cli('validate', ok=False).stderr)

    def test_html_is_escaped(self):
        self.init()
        self.add()
        data = self.registry()
        data['nodes'][0]['title'] = '<script>alert(1)</script>'
        self.save(data)
        self.run_cli('build')
        page = (self.root / 'research-site/stages/first.html').read_text()
        self.assertNotIn('<script>alert(1)</script>', page)
        self.assertIn('&lt;script&gt;', page)

    def test_output_cannot_overwrite_sources(self):
        self.init()
        self.add()
        config = self.root / 'research/project.json'
        data = json.loads(config.read_text())
        for path in ['.', 'research', '../outside']:
            data['output'] = path
            config.write_text(json.dumps(data))
            self.run_cli('build', ok=False)
        self.assertTrue((self.root / 'research/notebooks/first.md').is_file())

    def test_agent_install_is_explicit_and_refuses_conflicts(self):
        self.run_cli('install-agents')
        agents = self.root / '.codex/agents'
        self.assertEqual(len(list(agents.glob('*.toml'))), 8)
        self.assertEqual((agents / 'job_dispatcher.toml').read_bytes(),
                         (ROOT / 'plugins/research-workflow/agents/job_dispatcher.toml').read_bytes())
        maintainer = agents / 'research_mcp_maintainer.toml'
        self.assertEqual(maintainer.read_bytes(),
                         (ROOT / 'plugins/research-workflow/agents/research_mcp_maintainer.toml').read_bytes())
        first = next(agents.glob('*.toml'))
        first.write_text('custom existing agent')
        self.run_cli('install-agents', ok=False)
        self.assertEqual(first.read_text(), 'custom existing agent')
        audit = json.loads(self.run_cli('audit-agents').stdout)
        self.assertEqual(audit[first.name], 'review-merge-required')
        self.assertEqual(audit[maintainer.name], 'current' if first != maintainer else 'review-merge-required')

    def test_amend_records_history_and_preserves_identity(self):
        self.init()
        self.add()
        patch = self.root / 'patch.json'
        patch.write_text(json.dumps({'title': 'Corrected title'}))
        self.run_cli('amend', '--id', 'first', '--patch', str(patch))
        self.assertEqual(self.registry()['nodes'][0]['title'], 'Corrected title')
        events = [json.loads(line) for line in (self.root / 'research/events.jsonl').read_text().splitlines()]
        self.assertEqual(events[-1]['record']['before']['title'], 'First')
        patch.write_text(json.dumps({'id': 'new-identity'}))
        self.run_cli('amend', '--id', 'first', '--patch', str(patch), ok=False)
        self.assertEqual(self.registry()['nodes'][0]['id'], 'first')

    def test_link_adds_forward_edge_and_rejects_duplicate(self):
        self.init()
        self.add()
        self.add('second')
        args = ('link', '--earlier', 'first', '--later', 'second', '--relation', 'prerequisite_for',
                '--rationale', 'Synthetic dependency')
        self.run_cli(*args)
        self.run_cli(*args, ok=False)
        self.assertEqual(len(self.registry()['edges']), 1)

    def test_register_existing_notebook(self):
        self.init()
        self.add()
        data = self.registry()
        record = self.root / 'record.json'
        record.write_text(json.dumps(data['nodes'][0]))
        self.save({'schema_version': 1, 'nodes': [], 'edges': []})
        self.run_cli('register', '--record', str(record))
        self.run_cli('validate')

    def test_build_preserves_unowned_output_directory(self):
        self.init()
        self.add()
        output = self.root / 'research-site'
        output.mkdir()
        sentinel = output / 'important.txt'
        sentinel.write_text('keep me')
        self.run_cli('build', ok=False)
        self.assertEqual(sentinel.read_text(), 'keep me')

    def test_every_generated_local_link_resolves(self):
        from html.parser import HTMLParser
        from urllib.parse import unquote, urlsplit

        class Links(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = []

            def handle_starttag(self, tag, attrs):
                for key, value in attrs:
                    if key in ('href', 'src'):
                        self.links.append(value)

        self.init()
        self.add()
        self.add('second', '--after', 'first')
        notebook = self.root / 'research/notebooks/second.md'
        (self.root / 'research/example.csv').write_text('input,value\nload,1\n')
        notebook.write_text(notebook.read_text() + '\n[Inputs](../example.csv)\n[Earlier](first.md#question)\n')
        self.run_cli('build')
        for page in (self.root / 'research-site').rglob('*.html'):
            parser = Links()
            parser.feed(page.read_text())
            for href in parser.links:
                parsed = urlsplit(href)
                if not parsed.scheme and parsed.path:
                    self.assertTrue((page.parent / unquote(parsed.path)).is_file(), (page, href))

    def test_artifact_alias_cannot_escape_generated_output(self):
        data = self.completed()
        # This resolves back inside the project but the raw spelling includes traversal.
        alias = '../' + self.root.name + '/research/raw.txt'
        data['nodes'][0]['artifacts'][0]['path'] = alias
        self.save(data)
        self.run_cli('build')
        self.assertTrue((self.root / 'research-site/sources/research/raw.txt').is_file())
        self.assertFalse((self.root / 'research-site/research/raw.txt').exists())

    def test_notebook_fragment_must_resolve(self):
        self.init()
        self.add()
        notebook = self.root / 'research/notebooks/first.md'
        notebook.write_text(notebook.read_text() + '\n[Missing heading](#no-such-heading)\n')
        self.assertIn('fragment', self.run_cli('validate', ok=False).stderr)

    def test_multiple_existing_notebooks_can_be_registered_together(self):
        self.init()
        self.add()
        self.add('second', '--after', 'first')
        data = self.registry()
        self.save({'schema_version': 1, 'nodes': [], 'edges': []})
        records = self.root / 'records.json'
        records.write_text(json.dumps(data['nodes']))
        self.run_cli('register', '--record', str(records))
        self.assertEqual(len(self.registry()['nodes']), 2)

    def test_failed_history_write_preserves_registry_and_notebook(self):
        self.init()
        before = (self.root / 'research/registry.json').read_bytes()
        ledger = self.root / 'research/events.jsonl'
        ledger.unlink()
        ledger.mkdir()
        self.run_cli('new', '--id', 'first', '--title', 'First', '--stage', 'simulation', ok=False)
        self.assertEqual(before, (self.root / 'research/registry.json').read_bytes())
        self.assertFalse((self.root / 'research/notebooks/first.md').exists())

    def test_agent_install_rejects_dangling_symlink(self):
        with tempfile.TemporaryDirectory() as outside:
            destination = self.root / '.codex/agents'
            destination.mkdir(parents=True)
            target = Path(outside) / 'unexpected.toml'
            (destination / 'experiment_recorder.toml').symlink_to(target)
            self.run_cli('install-agents', ok=False)
            self.assertFalse(target.exists())
            self.assertEqual(len(list(destination.iterdir())), 1)

    def test_immutable_git_artifacts_do_not_require_duplicate_local_files(self):
        data = self.completed()
        artifact = data['nodes'][0]['artifacts'][0]
        artifact.update(repository='https://github.com/example/lab', commit='b' * 40)
        self.save(data)
        (self.root / 'research/raw.txt').unlink()
        self.run_cli('build')
        page = (self.root / 'research-site/stages/first.html').read_text()
        self.assertIn('/blob/' + 'b' * 40 + '/research/raw.txt', page)
        artifact['commit'] = 'main'
        self.save(data)
        self.assertIn('commit', self.run_cli('validate', ok=False).stderr)

    def test_stage_related_links_are_rendered_and_safe(self):
        self.init()
        self.add()
        data = self.registry()
        data['nodes'][0]['links'] = [{'label': 'Original report', 'url': 'https://example.com/report'}]
        self.save(data)
        self.run_cli('build')
        self.assertIn('href="https://example.com/report"', (self.root / 'research-site/stages/first.html').read_text())
        data['nodes'][0]['links'][0]['url'] = 'javascript:alert(1)'
        self.save(data)
        self.run_cli('validate', ok=False)


if __name__ == '__main__':
    unittest.main()
