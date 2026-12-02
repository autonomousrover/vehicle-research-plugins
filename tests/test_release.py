import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def test_current_release_versions(self):
        release = json.loads((ROOT / 'marketplace-release.json').read_text())
        self.assertEqual(release, {'version': '0.6.0', 'plugins': {
            'research-workflow': '0.6.0', 'engineering-story': '0.3.0'}})

    def test_release_packages_match_versions_and_are_reproducible(self):
        spec=importlib.util.spec_from_file_location('package_release',ROOT/'scripts/package_release.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as d:
            first=module.package(Path(d)/'first');second=module.package(Path(d)/'second')
            self.assertEqual(first,second)
            self.assertEqual(len(first),2)
            version=json.loads((ROOT/'marketplace-release.json').read_text())['plugins']['engineering-story']
            with ZipFile(Path(d)/'first'/f'engineering-story-{version}.zip') as archive:
                self.assertIn('.codex-plugin/plugin.json',archive.namelist())
                self.assertIn('skills/epic-story-writing/SKILL.md',archive.namelist())
                self.assertIn('skills/project-showcase/SKILL.md',archive.namelist())
                self.assertIn('agents/engineering_showcase_curator.toml',archive.namelist())
                self.assertIn('scripts/showcase.py',archive.namelist())
                self.assertIn('references/showcase-contract.md',archive.namelist())
                self.assertIn('references/publication-plan.md',archive.namelist())
                self.assertIn('agents/engineering_evidence_classifier.toml',archive.namelist())
                self.assertFalse(any('__pycache__' in p for p in archive.namelist()))
