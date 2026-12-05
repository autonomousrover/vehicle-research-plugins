import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def test_current_release_versions(self):
        release = json.loads((ROOT / 'marketplace-release.json').read_text())
        self.assertEqual(release, {'version': '0.7.1', 'plugins': {
            'research-workflow': '0.7.1', 'engineering-story': '0.3.2'}})

    def test_research_package_has_discoverable_mcp_skill_and_reference_closure(self):
        spec = importlib.util.spec_from_file_location('package_release', ROOT / 'scripts/package_release.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            module.package(directory)
            version = json.loads((ROOT / 'marketplace-release.json').read_text())['plugins']['research-workflow']
            with ZipFile(Path(directory) / f'research-workflow-{version}.zip') as archive:
                skill_path = 'skills/mcp-catalog/SKILL.md'
                self.assertIn(skill_path, archive.namelist())
                self.assertIn('agents/research_mcp_maintainer.toml', archive.namelist())
                manifest = json.loads(archive.read('.codex-plugin/plugin.json'))
                self.assertEqual(manifest['skills'], './skills/')
                self.assertTrue(any('$research-workflow:mcp-catalog' in prompt
                                    for prompt in manifest['interface']['defaultPrompt']))
                # The ZIP must be usable outside the checkout: every local
                # Markdown reference reachable from this skill is included.
                pending = [skill_path]
                visited = set()
                while pending:
                    current = pending.pop()
                    if current in visited:
                        continue
                    visited.add(current)
                    content = archive.read(current).decode()
                    self.assertEqual(content, (ROOT / 'plugins/research-workflow' / current).read_text())
                    for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)', content):
                        if target.startswith(('https://', 'http://', '#')):
                            continue
                        source = ROOT / 'plugins/research-workflow'
                        resolved = (source / current).parent.joinpath(target.split('#')[0]).resolve()
                        self.assertTrue(resolved.is_relative_to(source))
                        member = resolved.relative_to(source).as_posix()
                        self.assertIn(member, archive.namelist())
                        if member.endswith('.md'):
                            pending.append(member)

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
