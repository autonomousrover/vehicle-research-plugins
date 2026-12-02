#!/usr/bin/env python3
"""Check local marketplace paths, plugin identities, skill metadata and agent TOMLs."""
import json
from pathlib import Path
import re
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def check():
    marketplace = json.loads((ROOT / '.agents/plugins/marketplace.json').read_text())
    release = json.loads((ROOT / 'marketplace-release.json').read_text())
    assert re.fullmatch(r'\d+\.\d+\.\d+',release['version'])
    assert marketplace['name'] and marketplace['interface']['displayName']
    names = set()
    for entry in marketplace['plugins']:
        assert entry['name'] not in names, 'duplicate plugin name'
        names.add(entry['name'])
        source = entry['source']
        assert source['source'] == 'local' and source['path'].startswith('./')
        plugin = (ROOT / source['path']).resolve()
        assert plugin.is_relative_to(ROOT) and plugin.is_dir(), 'plugin path escapes marketplace'
        assert entry['policy']['installation'] in ('AVAILABLE', 'INSTALLED_BY_DEFAULT', 'NOT_AVAILABLE')
        assert entry['policy']['authentication'] in ('ON_USE', 'ON_INSTALL')
        assert entry['category']
        manifest = json.loads((plugin / '.codex-plugin/plugin.json').read_text())
        assert manifest['name'] == entry['name']
        assert release['plugins'][entry['name']] == manifest['version'], 'release/plugin version mismatch'
        assert re.fullmatch(r'\d+\.\d+\.\d+', manifest['version'])
        assert manifest['description'] and manifest['interface']['displayName']
        skills = (plugin / manifest['skills']).resolve()
        assert skills.is_relative_to(plugin)
        skill_names = set()
        for skill in skills.glob('*/SKILL.md'):
            text = skill.read_text()
            assert text.startswith('---\n')
            frontmatter = text.split('---', 2)[1]
            name = re.search(r'^name: ([a-z0-9-]+)$', frontmatter, re.M)
            description = re.search(r'^description: (.+)$', frontmatter, re.M)
            assert name and name[1] == skill.parent.name, f'skill name mismatch: {skill}'
            assert name[1] not in skill_names
            skill_names.add(name[1])
            assert description and len(description[1]) <= 1024
            assert text.count('\n') < 200, f'excessive skill entrypoint: {skill}'
        assert skill_names, 'no skills'
        for path in plugin.glob('agents/*.toml'):
            agent = tomllib.loads(path.read_text())
            assert agent['name'] == path.stem
            assert agent['description'] and agent['developer_instructions']
            assert not {'sandbox_mode', 'approval_policy', 'mcp_servers'} & agent.keys()
        print(f'{entry["name"]} {manifest["version"]}: {len(skill_names)} skills; agent TOMLs valid')
    assert set(release['plugins']) == names, 'release catalog differs from marketplace'
    print(f'Marketplace {release["version"]} valid: {len(names)} plugin(s)')


if __name__ == '__main__':
    try:
        check()
    except (AssertionError, KeyError, ValueError, OSError) as error:
        print(f'error: {error}', file=sys.stderr)
        sys.exit(1)
