import copy
import hashlib
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'plugins/engineering-story/scripts'))
from test_showcase import fixture, put
import showcase


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.draft = fixture(self.root)
        self.proposal = {'cards': copy.deepcopy(self.draft['cards']),
                         'current_confirmed': {'edition_id': None, 'cards': copy.deepcopy(self.draft['cards'])},
                         'publication_experiments': [{'node_id': 'experiment-0', 'major': True,
                             'interactive': self.draft['cards'][0]['interactive']}],
                         'reviews': [], 'software_reconciled': False}

    def plan(self):
        self.assertTrue(hasattr(showcase, 'plan_publication'), 'publication gate is missing')
        return showcase.plan_publication(self.root, self.proposal)

    def review(self):
        self.proposal['reviews'] = [{'node_id': 'experiment-0', 'decision': 'feature', 'rationale': 'Actual integrated finding.'}]
        self.proposal['software_reconciled'] = True

    def test_major_interactive_publication_requires_review_even_without_selection_change(self):
        plan = self.plan()
        self.assertEqual(plan['review_required'], ['experiment-0'])
        self.assertFalse(plan['ready'])
        self.assertIn('showcase-review:experiment-0', plan['blockers'])
        self.assertIn('software-reconciliation', plan['blockers'])
        self.review()
        self.assertTrue(self.plan()['ready'])

    def test_changed_selection_order_preview_and_claim_require_preserved_outgoing_edition(self):
        self.review()
        changes = [lambda c: c.reverse(), lambda c: c[0].update(title='Changed headline'),
                   lambda c: c[0].update(caption='Changed claim'),
                   lambda c: c[0]['preview'].update(path='images/replacement.svg')]
        put(self.root, 'images/replacement.svg', '<svg xmlns="http://www.w3.org/2000/svg"/>')
        registry = json.loads((self.root / 'research/registry.json').read_text())
        registry['nodes'][0]['artifacts'].append(copy.deepcopy(self.draft['cards'][0]['preview']) | {'path': 'images/replacement.svg'})
        put(self.root, 'research/registry.json', json.dumps(registry))
        for change in changes:
            with self.subTest(change=change):
                self.proposal['cards'] = copy.deepcopy(self.draft['cards'])
                change(self.proposal['cards'])
                plan = self.plan()
                self.assertTrue(plan['preservation_required'])
                self.assertFalse(plan['ready'])
                self.assertIn('preserve-current-confirmed', plan['blockers'])
        showcase.record(self.root, self.draft)
        self.proposal['current_confirmed']['edition_id'] = 'first'
        self.assertTrue(self.plan()['ready'])
        (self.root / 'archive/first/index.html').write_text('Tamper')
        with self.assertRaisesRegex(ValueError, 'hash'): self.plan()

    def test_stale_archive_identity_does_not_satisfy_preservation(self):
        self.review()
        showcase.record(self.root, self.draft)
        self.proposal['current_confirmed']['edition_id'] = 'first'
        self.proposal['current_confirmed']['cards'][0]['caption'] = 'An unarchived outgoing claim'
        plan = self.plan()
        self.assertFalse(plan['ready'])
        self.assertIn('preserve-current-confirmed', plan['blockers'])

    def test_relocated_archive_can_retain_original_presentation_and_plan_is_read_only(self):
        self.review()
        original_cards = copy.deepcopy(self.draft['cards'])
        self.draft['presentation'] = original_cards
        viewer = put(self.root, 'archive/first/viewer.html', '<h1>Recorded interactive replay</h1>')
        self.draft['cards'][0]['interactive']['path'] = viewer['path']
        showcase.record(self.root, self.draft)
        self.proposal['current_confirmed']['edition_id'] = 'first'
        self.proposal['cards'][0]['caption'] = 'A new finding'
        before = {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        first = self.plan()
        self.assertTrue(first['ready'])
        self.assertEqual(first['preserved_edition'], 'first')
        self.assertEqual(first, self.plan())
        self.assertEqual(before, {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_prepared_edition_cannot_be_recorded_as_a_publication(self):
        self.draft.update(publication_status='prepared', published_at=None, date_evidence='Local preview only.')
        with self.assertRaisesRegex(ValueError, 'prepared|publication'): showcase.record(self.root, self.draft)
        self.assertFalse((self.root / 'research/showcases/first.json').exists())

    def test_cad_layout_and_visualization_use_count_without_claiming_physical_evidence(self):
        registry = json.loads((self.root / 'research/registry.json').read_text())
        for node, stage in zip(registry['nodes'][:3], ['design', 'layout', 'analysis']):
            node.update(stage=stage, evidence_kind='documentation')
        put(self.root, 'research/registry.json', json.dumps(registry))
        self.assertEqual(showcase.validate(self.root)['usage']['model'], ['experiment-0', 'experiment-1', 'experiment-2'])
        showcase.record(self.root, self.draft)
        showcase.build(self.root)
        self.assertIn('Documentation', (self.root / 'showcase-site/index.html').read_text())
        registry['nodes'][0]['sources'] = []
        put(self.root, 'research/registry.json', json.dumps(registry))
        self.assertNotIn('experiment-0', showcase.validate(self.root)['usage']['model'])

    def test_presentation_cannot_describe_different_claim_or_viewer_than_archive(self):
        for field in ['caption', 'viewer']:
            draft = copy.deepcopy(self.draft)
            draft['presentation'] = copy.deepcopy(draft['cards'])
            if field == 'caption':
                draft['presentation'][0]['caption'] = 'Unrelated publication claim'
            else:
                draft['presentation'][0]['interactive']['source']['commit'] = 'b' * 40
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'Presentation'):
                showcase.record(self.root, draft)

    def test_archived_preview_relocation_preserves_registered_original_identity(self):
        self.review()
        self.draft['presentation'] = copy.deepcopy(self.draft['cards'])
        self.draft['cards'][0]['preview'] = put(self.root, 'archive/first/preview.svg',
                                               (self.root / self.draft['cards'][0]['preview']['path']).read_text())
        showcase.record(self.root, self.draft)
        self.proposal['current_confirmed']['edition_id'] = 'first'
        self.proposal['cards'][0]['caption'] = 'New claim'
        self.assertTrue(self.plan()['ready'])
        edition = json.loads((self.root / 'research/showcases/first.json').read_text())
        self.assertEqual(edition['cards'][0]['experiment_snapshot']['artifacts'][0]['path'], 'images/experiment-0.svg')

    def test_registry_metadata_changes_do_not_change_pinned_display_fingerprint(self):
        self.review()
        for card in self.proposal['cards'] + self.proposal['current_confirmed']['cards']:
            card['interactive']['sha256'] = hashlib.sha256((self.root / card['interactive']['path']).read_bytes()).hexdigest()
        before = self.plan()['proposed_fingerprint']
        registry = json.loads((self.root / 'research/registry.json').read_text())
        registry['nodes'][0]['title'] = 'Corrected internal registry title'
        registry['nodes'][0]['status'] = 'superseded'
        put(self.root, 'research/registry.json', json.dumps(registry))
        self.assertEqual(self.plan()['proposed_fingerprint'], before)

    def test_existing_archive_with_different_viewer_source_does_not_match(self):
        self.review()
        showcase.record(self.root, self.draft)
        self.proposal['current_confirmed']['edition_id'] = 'first'
        self.proposal['current_confirmed']['cards'][0]['interactive']['source']['commit'] = 'b' * 40
        self.assertIn('preserve-current-confirmed', self.plan()['blockers'])

    def test_review_may_retain_cards_with_major_experiment_in_related_history(self):
        self.review()
        registry = json.loads((self.root / 'research/registry.json').read_text())
        new_node = copy.deepcopy(registry['nodes'][0])
        new_node['id'] = 'new-major'
        registry['nodes'].append(new_node)
        put(self.root, 'research/registry.json', json.dumps(registry))
        self.proposal['publication_experiments'][0]['node_id'] = 'new-major'
        self.proposal['reviews'] = [{'node_id': 'new-major', 'decision': 'retain-current',
                                    'rationale': 'Current four demos better explain the system; link new report as related history.'}]
        self.assertTrue(self.plan()['ready'])

    def test_cli_gate_emits_prepared_state_and_nonzero_when_blocked(self):
        path = self.root / 'proposal.json'
        path.write_text(json.dumps(self.proposal))
        result = subprocess.run([sys.executable, str(ROOT / 'plugins/engineering-story/scripts/showcase.py'),
                                 '--root', str(self.root), 'plan-publication', '--proposal', str(path), '--check'],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertFalse(json.loads(result.stdout)['published'])
        self.review()
        path.write_text(json.dumps(self.proposal))
        ready = subprocess.run([sys.executable, str(ROOT / 'plugins/engineering-story/scripts/showcase.py'),
                                '--root', str(self.root), 'plan-publication', '--proposal', str(path), '--check'],
                               text=True, capture_output=True)
        self.assertEqual(ready.returncode, 0, ready.stderr)
        self.assertEqual(json.loads(ready.stdout)['state'], 'prepared')

    def test_review_decision_and_first_publication_are_validated(self):
        self.review()
        self.proposal['current_confirmed'] = {'edition_id': None, 'cards': []}
        self.assertTrue(self.plan()['ready'])
        self.proposal['reviews'][0]['decision'] = 'retain-current'
        with self.assertRaisesRegex(ValueError, 'feature|decision'): self.plan()
        self.proposal['reviews'][0]['decision'] = 'feature'
        self.proposal['publication_experiments'][0]['node_id'] = 'unknown'
        with self.assertRaisesRegex(ValueError, 'Unknown'): self.plan()
