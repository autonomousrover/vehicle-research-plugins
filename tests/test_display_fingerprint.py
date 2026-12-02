"""All homepage evidence labels and click destinations participate in preservation."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'plugins/engineering-story/scripts'))
import showcase
from test_showcase import fixture,put


class DisplayFingerprintTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.draft=fixture(self.root)
        for card in self.draft['cards']:
            card['scope_label']='Recorded simulation'
            card['results_page']=card['interactive']['path']
        self.proposal={'cards':copy.deepcopy(self.draft['cards']),
            'current_confirmed':{'edition_id':None,'cards':copy.deepcopy(self.draft['cards'])},
            'publication_experiments':[],'reviews':[],'software_reconciled':True}

    def test_scope_label_and_result_destination_changes_require_prior_preservation(self):
        for field,value in [('scope_label','Physically measured performance'),('results_page','history/stages/experiment-1.html')]:
            with self.subTest(field=field):
                proposal=copy.deepcopy(self.proposal);proposal['cards'][0][field]=value
                plan=showcase.plan_publication(self.root,proposal)
                self.assertTrue(plan['preservation_required'])
                self.assertIn(field,plan['changed_fields'])
                self.assertIn('preserve-current-confirmed',plan['blockers'])
                self.assertNotEqual(plan['proposed_fingerprint'],plan['current_fingerprint'])

    def legacy_presentation(self):
        showcase.record(self.root,self.draft)
        path=self.root/'research/showcases/first.json'
        edition=json.loads(path.read_text())
        for card in edition['presentation']:
            card.pop('scope_label',None);card.pop('results_page',None)
        data=showcase.encoded(edition);path.write_bytes(data)
        config=json.loads((self.root/'research/showcase.json').read_text())
        config['editions'][0]['sha256']=hashlib.sha256(data).hexdigest()
        put(self.root,'research/showcase.json',json.dumps(config))
        return edition,data

    def test_old_canonical_records_recover_claim_fields_from_frozen_cards_without_rewrite(self):
        edition,before=self.legacy_presentation()
        self.assertTrue(hasattr(showcase,'edition_presentation'),'Need source-backed legacy presentation normalization')
        normalized=showcase.edition_presentation(self.root,edition)
        self.assertEqual(normalized[0]['scope_label'],'Recorded simulation')
        self.assertEqual(normalized[0]['results_page'],'demos/experiment-0.html')
        proposal=copy.deepcopy(self.proposal);proposal['current_confirmed']['edition_id']='first'
        proposal['cards'][0]['scope_label']='Updated model scope'
        plan=showcase.plan_publication(self.root,proposal)
        self.assertTrue(plan['ready'])
        self.assertEqual(plan['preserved_edition'],'first')
        self.assertEqual((self.root/'research/showcases/first.json').read_bytes(),before)

    def test_unknown_legacy_claims_remain_null_and_cannot_match_new_known_claims(self):
        for card in self.draft['cards']:
            card.pop('scope_label');card.pop('results_page')
        edition,before=self.legacy_presentation()
        self.assertTrue(hasattr(showcase,'edition_presentation'),'Need explicit unknown legacy claim fields')
        normalized=showcase.edition_presentation(self.root,edition)
        self.assertIsNone(normalized[0]['scope_label'])
        self.assertIsNone(normalized[0]['results_page'])
        self.assertNotEqual(normalized,showcase.presentation(self.root,self.proposal['current_confirmed']['cards']))
        proposal=copy.deepcopy(self.proposal);proposal['current_confirmed']['edition_id']='first'
        proposal['cards'][0]['caption']='Updated new claim'
        self.assertIn('preserve-current-confirmed',showcase.plan_publication(self.root,proposal)['blockers'])
        self.assertEqual((self.root/'research/showcases/first.json').read_bytes(),before)

    def test_explicit_null_cannot_hide_known_archive_scope(self):
        draft=copy.deepcopy(self.draft)
        draft['presentation']=copy.deepcopy(draft['cards'])
        draft['presentation'][0]['scope_label']=None
        with self.assertRaisesRegex(ValueError,'Presentation'):showcase.record(self.root,draft)

    def test_new_result_destinations_are_checked(self):
        self.proposal['cards'][0]['results_page']='missing-results.html'
        with self.assertRaisesRegex(ValueError,'Missing'):showcase.plan_publication(self.root,self.proposal)
