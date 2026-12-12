import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def test_current_release_versions(self):
        release = json.loads((ROOT / 'marketplace-release.json').read_text())
        self.assertEqual(release, {'version': '0.9.1', 'plugins': {
            'research-workflow': '0.8.1', 'engineering-story': '0.3.2',
            'cad-topology': '0.1.0', 'cad-simplification': '0.1.0'}})

    def test_cad_packages_run_independently_and_include_local_references(self):
        spec = importlib.util.spec_from_file_location('package_release', ROOT / 'scripts/package_release.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        plugins = {
            'cad-topology': ('check-geometry', 'cad_geometry_specialist', 'geometry.py'),
            'cad-simplification': ('compare-assemblies', 'assembly_simplification_specialist', 'compare.py'),
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            module.package(root / 'release')
            for name, (skill, role, script) in plugins.items():
                with ZipFile(root / 'release' / f'{name}-0.1.0.zip') as archive:
                    self.assertIn(f'agents/{role}.toml', archive.namelist())
                    pending = [f'skills/{skill}/SKILL.md']
                    visited = set()
                    while pending:
                        member = pending.pop()
                        if member in visited:
                            continue
                        visited.add(member)
                        self.assertIn(member, archive.namelist())
                        content = archive.read(member).decode()
                        for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)', content):
                            if target.startswith(('https://', 'http://', '#')):
                                continue
                            plugin = ROOT / 'plugins' / name
                            resolved = (plugin / member).parent.joinpath(target.split('#')[0]).resolve()
                            self.assertTrue(resolved.is_relative_to(plugin))
                            reference = resolved.relative_to(plugin).as_posix()
                            self.assertIn(reference, archive.namelist())
                            if reference.endswith('.md'):
                                pending.append(reference)
                    installed = root / name
                    archive.extractall(installed)
                result = subprocess.run([sys.executable, '-B', str(installed / 'scripts' / script), '--help'],
                                        cwd=root, capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                if name == 'cad-simplification':
                    result = subprocess.run([
                        sys.executable, '-B', str(installed / 'scripts' / script), 'compare',
                        str(installed / 'examples/comparison.json'), '--output', str(root / 'report')],
                        cwd=root, capture_output=True, text=True, timeout=15)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout)['recommendation'], 'insufficient-evidence')

    def test_dispatch_package_runs_outside_the_checkout(self):
        spec = importlib.util.spec_from_file_location('package_release', ROOT / 'scripts/package_release.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            module.package(root / 'release')
            version = json.loads((ROOT / 'marketplace-release.json').read_text())['plugins']['research-workflow']
            with ZipFile(root / 'release' / f'research-workflow-{version}.zip') as archive:
                archive.extractall(root / 'installed')
            installed = root / 'installed'
            for path in ['skills/job-dispatch/SKILL.md', 'agents/job_dispatcher.toml',
                         'references/job-dispatch.md', 'references/cloud-execution.md',
                         'references/dispatch-policy.json', 'references/remote-dispatch-policy.json']:
                self.assertTrue((installed / path).is_file(), path)
            result = subprocess.run([sys.executable, '-B', str(installed / 'scripts/job_dispatch.py'),
                                     'status', '--workspace', str(root),
                                     '--state-root', str(root / 'state')],
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIsInstance(json.loads(result.stdout), dict)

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
                lifecycle = archive.read('references/mcp-lifecycle.md').decode()
                self.assertIn('do not rely on editing a cache', lifecycle)
                role = archive.read('agents/research_mcp_maintainer.toml').decode()
                self.assertIn('never a persistent live handle', role)
                self.assertNotIn('Keep this connection', role)
                self.assertIn('bounded direct SDK', archive.read('references/mcp-catalog.md').decode())
                manifest = json.loads(archive.read('.codex-plugin/plugin.json'))
                self.assertEqual(manifest['skills'], './skills/')
                self.assertTrue(any('$research-workflow:mcp-catalog' in prompt
                                    for prompt in manifest['interface']['defaultPrompt']))
                # The ZIP must be usable outside the checkout: every local
                # Markdown reference reachable from this skill is included.
                pending = [skill_path, 'skills/job-dispatch/SKILL.md']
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
            self.assertEqual(len(first),4)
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
